"""
Simulation engine for the evolutionary trait simulation.
"""

import random
import config
from world import World
from organism import Organism
from species import Species


class Simulation:
    """Main simulation engine managing the evolutionary process."""
    
    def __init__(self, width, height, wraparound=False):
        """
        Initialize the simulation.
        
        Args:
            width: Grid width
            height: Grid height
            wraparound: Whether world wraps around
        """
        self.world = World(width, height, wraparound)
        
        # Simulation state
        self.running = False
        self.paused = False
        self.stopped = False
        self.time_step = 0
        self.reproduction_cycle = 0
        
        # Species tracking
        self.species_dict = {}  # species_id -> Species object
        self.species_populations = {}  # species_id -> count
        
        # Statistics
        self.total_mutations = 0
        self.extinct_species = set()
        
        # Configuration (will be set from UI)
        self.mutation_probability = config.DEFAULT_MUTATION_PROBABILITY
        self.mutation_variance = config.DEFAULT_MUTATION_VARIANCE
        self.mutation_bias_strength = config.DEFAULT_MUTATION_BIAS_STRENGTH
        self.max_living_mutations = config.MAX_LIVING_MUTATIONS
        self.random_death_probability = config.DEFAULT_RANDOM_DEATH_PROBABILITY
        self.energy_spawn_rate = config.DEFAULT_ENERGY_SPAWN_RATE
        self.energy_spawn_amount = config.DEFAULT_ENERGY_AMOUNT
        self.reproduction_cycle_interval = config.DEFAULT_REPRODUCTION_CYCLE
    
    def add_initial_species(self, species, count):
        """
        Add an initial species with a certain population count.
        
        Args:
            species: Species object
            count: Number of organisms to create
        """
        self.species_dict[species.id] = species
        self.species_populations[species.id] = 0
        
        # Randomly distribute organisms
        for _ in range(count):
            x = random.randint(0, self.world.width - 1)
            y = random.randint(0, self.world.height - 1)
            organism = Organism(x, y, species, self.world)
            self.world.add_organism(organism)
            self.species_populations[species.id] += 1
    
    def initialize_energy(self, density, energy_amount):
        """Initialize energy resources."""
        self.world.initialize_energy(density, energy_amount)
    
    def start(self):
        """Start the simulation."""
        self.running = True
        self.paused = False
        self.stopped = False
    
    def pause(self):
        """Pause the simulation."""
        self.paused = True
    
    def resume(self):
        """Resume the simulation."""
        self.paused = False
    
    def stop(self):
        """Stop the simulation."""
        self.stopped = True
        self.running = False
        self.paused = False
    
    def reset(self):
        """Reset the simulation to initial state."""
        self.world = World(self.world.width, self.world.height, self.world.wraparound)
        self.running = False
        self.paused = False
        self.stopped = False
        self.time_step = 0
        self.reproduction_cycle = 0
        self.species_dict = {}
        self.species_populations = {}
        self.total_mutations = 0
        self.extinct_species = set()
    
    def step(self, num_steps=1):
        """
        Execute one or more time steps of the simulation.
        
        Args:
            num_steps: Number of steps to execute (default 1)
        """
        if not self.running or self.paused or self.stopped:
            return
        
        for _ in range(num_steps):
            if not self.running or self.paused or self.stopped:
                break
            self._single_step()
    
    def _single_step(self):
        """Execute a single time step of the simulation."""
        
        self.time_step += 1
        
        # 1. Update organisms (age, energy, random death)
        organisms_to_remove = []
        for organism in self.world.organisms[:]:
            alive = organism.update(self.random_death_probability)
            if not alive:
                # Organism dies, leave energy at death location
                energy_left = organism.die()
                self.world.add_energy(organism.x, organism.y, energy_left)
                organisms_to_remove.append(organism)
        
        # Remove dead organisms
        for organism in organisms_to_remove:
            self.world.remove_organism(organism)
            self.species_populations[organism.species.id] -= 1
            if self.species_populations[organism.species.id] <= 0:
                self.extinct_species.add(organism.species.id)
        
        # 2. Movement: organisms move towards nearest energy source
        # Filter to only alive organisms once
        alive_organisms = [org for org in self.world.organisms if org.is_alive()]
        organisms_moved = False
        
        for organism in alive_organisms:
            target = organism.find_nearest_energy_source()
            if target:
                old_x, old_y = organism.x, organism.y
                moved = organism.move(target[0], target[1])
                if moved and (organism.x != old_x or organism.y != old_y):
                    self.world.move_organism(organism, old_x, old_y, organism.x, organism.y)
                    organisms_moved = True
        
        # Update grid positions (only if organisms moved)
        if organisms_moved:
            self.world.update_organism_positions()
        
        # 3. Energy consumption and fighting
        # Only check cells that have organisms or energy (optimization)
        cells_to_check = set()
        for org in self.world.organisms:
            if org.is_alive():
                cells_to_check.add((org.x, org.y))
        # Also check energy locations
        cells_to_check.update(self.world.energy_locations)
        
        for x, y in cells_to_check:
            organisms_here = self.world.get_organisms_at(x, y)
            energy_here = self.world.get_energy(x, y)
            
            if organisms_here and energy_here > 0:
                    # Multiple organisms at same energy source - they fight
                    if len(organisms_here) > 1:
                        # Optimized fighting: calculate win probabilities for all, pick winner
                        # Calculate total power for probability weighting
                        total_power = sum(org.power for org in organisms_here)
                        if total_power > 0:
                            # Weighted random selection based on power
                            rand_val = random.random() * total_power
                            cumulative = 0
                            winner = None
                            for org in organisms_here:
                                cumulative += org.power
                                if rand_val <= cumulative:
                                    winner = org
                                    break
                        else:
                            # All have zero power, random winner
                            winner = random.choice(organisms_here)
                        
                        # All losers die - winner gets their energy
                        total_loser_energy = 0
                        for org in organisms_here:
                            if org != winner:
                                energy_left = org.die()
                                total_loser_energy += energy_left  # Collect energy from losers
                                self.world.remove_organism(org)
                                self.species_populations[org.species.id] -= 1
                                if self.species_populations[org.species.id] <= 0:
                                    self.extinct_species.add(org.species.id)
                        
                        # Winner gains energy from losers and food
                        if winner:
                            # First, add energy from losers (up to max_energy)
                            energy_from_losers = min(total_loser_energy, winner.max_energy - winner.energy)
                            winner.energy += energy_from_losers
                            
                            # Then, consume food energy (up to max_energy)
                            energy_consumed = min(energy_here, winner.max_energy - winner.energy)
                            self.world.consume_energy(x, y, energy_consumed)
                            winner.energy += energy_consumed
                            
                            # Cap at max_energy
                            if winner.energy > winner.max_energy:
                                winner.energy = winner.max_energy
                            
                            # If there's leftover energy from losers that couldn't fit, leave it at location
                            leftover_energy = total_loser_energy - energy_from_losers
                            if leftover_energy > 0:
                                self.world.add_energy(x, y, leftover_energy)
                    else:
                        # Single organism consumes energy
                        organism = organisms_here[0]
                        energy_consumed = min(energy_here, organism.max_energy - organism.energy)
                        self.world.consume_energy(x, y, energy_consumed)
                        organism.energy += energy_consumed
                        if organism.energy > organism.max_energy:
                            organism.energy = organism.max_energy
        
        # 4. Reproduction (periodic)
        if self.time_step % self.reproduction_cycle_interval == 0:
            new_organisms = []
            # Check if we can create new mutations (not at max limit)
            can_mutate = self.can_create_new_mutation()
            # Use alive_organisms list from movement step (already filtered)
            for organism in alive_organisms:
                offspring = organism.reproduce(self.mutation_probability, self.mutation_variance, can_mutate)
                for child in offspring:
                    # Check if mutation created new species
                    if child.species.id not in self.species_dict:
                        self.species_dict[child.species.id] = child.species
                        self.species_populations[child.species.id] = 0
                        self.total_mutations += 1
                    
                    self.world.add_organism(child)
                    self.species_populations[child.species.id] += 1
                    new_organisms.append(child)
        
        # 5. Random energy spawning (throttled for performance)
        # Only spawn energy occasionally to reduce computation
        if self.time_step % 5 == 0:  # Every 5 steps
            self.world.spawn_random_energy(self.energy_spawn_rate, self.energy_spawn_amount)
        
        # 6. Periodic cleanup of stale energy locations (every 100 steps for performance)
        # This keeps the energy_locations cache small and accurate
        if self.time_step % 100 == 0:
            self.world.cleanup_energy_locations()
    
    def run_steps(self, num_steps):
        """
        Run a specific number of simulation steps (batch processing).
        Useful for preprocessing or running simulation without visualization.
        
        Args:
            num_steps: Number of steps to run
        
        Returns:
            Statistics after running the steps
        """
        was_running = self.running
        was_paused = self.paused
        
        # Temporarily set state to allow running
        self.running = True
        self.paused = False
        
        # Run the steps
        for _ in range(num_steps):
            self._single_step()
        
        # Restore original state
        self.running = was_running
        self.paused = was_paused
        
        return self.get_statistics()
    
    def count_living_mutations(self):
        """
        Count the number of living mutated species (mutations with population > 0).
        
        Returns:
            Number of living mutated species
        """
        count = 0
        for species_id, species in self.species_dict.items():
            if species.mutation_index > 0:  # It's a mutated species
                if self.species_populations.get(species_id, 0) > 0:  # Has living organisms
                    count += 1
        return count
    
    def can_create_new_mutation(self):
        """
        Check if a new mutation can be created (not at max limit).
        
        Returns:
            True if mutations are allowed, False if at max limit
        """
        return self.count_living_mutations() < self.max_living_mutations
    
    def get_statistics(self):
        """
        Get current simulation statistics.
        
        Returns:
            Dict with statistics
        """
        return {
            'time_step': self.time_step,
            'total_organisms': len(self.world.organisms),
            'species_populations': self.species_populations.copy(),
            'total_species': len(self.species_dict),
            'total_mutations': self.total_mutations,
            'extinct_species': len(self.extinct_species),
            'living_mutations': self.count_living_mutations(),
        }
    
    def get_end_report(self):
        """
        Generate end-of-simulation report.
        
        Returns:
            Dict with report data
        """
        surviving_species = {
            species_id: count 
            for species_id, count in self.species_populations.items() 
            if count > 0
        }
        
        initial_species = [s for s in self.species_dict.values() if not s.name.endswith('_mutated')]
        mutated_species = [s for s in self.species_dict.values() if s.name.endswith('_mutated')]
        
        return {
            'time_steps': self.time_step,
            'surviving_species': surviving_species,
            'total_species_created': len(self.species_dict),
            'initial_species_count': len(initial_species),
            'mutated_species_count': len(mutated_species),
            'total_mutations': self.total_mutations,
            'extinct_species_count': len(self.extinct_species),
            'species_details': {
                species_id: {
                    'name': self.species_dict[species_id].name,
                    'population': self.species_populations.get(species_id, 0),
                    'is_mutated': self.species_dict[species_id].name.endswith('_mutated'),
                    'selection_coefficients': self.species_dict[species_id].selection_coefficients
                }
                for species_id in self.species_dict.keys()
            }
        }

