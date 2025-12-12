"""
Organism class representing individual organisms in the simulation.
"""

import random
import config


class Organism:
    """Represents an individual organism with energy, traits, and behaviors."""
    
    def __init__(self, x, y, species, world):
        """
        Initialize an organism.
        
        Args:
            x, y: Grid coordinates
            species: Species object this organism belongs to
            world: Reference to the World object
        """
        self.x = x
        self.y = y
        self.species = species
        self.world = world
        
        # Age and lifespan
        self.age = 0
        self.max_age = species.get_trait_value(config.DEFAULT_MAX_AGE, 'max_age')
        
        # Energy (using species selection coefficients)
        self.max_energy = species.get_trait_value(config.DEFAULT_MAX_ENERGY, 'max_energy')
        self.min_reproduction_energy = species.get_trait_value(
            config.DEFAULT_MIN_REPRODUCTION_ENERGY, 'min_reproduction_energy'
        )
        self.birth_energy = species.get_trait_value(config.DEFAULT_BIRTH_ENERGY, 'birth_energy')
        self.energy = self.birth_energy
        
        # Movement
        self.speed = species.get_trait_value(config.DEFAULT_MOVEMENT_SPEED, 'speed')
        self.movement_energy_cost = species.get_trait_value(
            config.DEFAULT_ENERGY_EXPENDITURE_MOVEMENT, 'movement_energy_cost'
        )
        
        # Power
        self.power = species.get_trait_value(config.DEFAULT_POWER, 'power')
        self.power_energy_cost = species.get_trait_value(
            config.DEFAULT_POWER_ENERGY_COST, 'power_energy_cost'
        )
        
        # Reproduction
        self.min_offspring = config.DEFAULT_MIN_OFFSPRING
        self.max_offspring = config.DEFAULT_MAX_OFFSPRING
    
    def update_energy(self):
        """Update energy based on power maintenance cost."""
        self.energy -= self.power_energy_cost
        if self.energy < 0:
            self.energy = 0
    
    def move(self, target_x, target_y):
        """
        Move towards a target location.
        
        Args:
            target_x, target_y: Target coordinates
        
        Returns:
            True if movement occurred, False otherwise
        """
        # If already at target, don't move
        if self.x == target_x and self.y == target_y:
            return False
        
        # Calculate movement direction
        dx = target_x - self.x
        dy = target_y - self.y
        
        # Handle wraparound if enabled
        if self.world.wraparound:
            grid_width = self.world.width
            grid_height = self.world.height
            
            # Check wraparound distance
            if abs(dx) > grid_width / 2:
                dx = dx - grid_width if dx > 0 else dx + grid_width
            if abs(dy) > grid_height / 2:
                dy = dy - grid_height if dy > 0 else dy + grid_height
        
        # Normalize direction
        distance = (dx**2 + dy**2)**0.5
        if distance <= 0:
            return False
        
        # Calculate how many steps we can afford based on energy
        max_affordable_steps = int(self.energy / self.movement_energy_cost) if self.movement_energy_cost > 0 else int(self.speed)
        
        # Move one step towards target (based on speed and available energy)
        steps = min(int(self.speed), int(distance), max_affordable_steps)
        
        if steps > 0:
            move_x = int((dx / distance) * steps)
            move_y = int((dy / distance) * steps)
            
            new_x = self.x + move_x
            new_y = self.y + move_y
            
            # Handle boundaries
            if self.world.wraparound:
                new_x = new_x % self.world.width
                new_y = new_y % self.world.height
            else:
                new_x = max(0, min(new_x, self.world.width - 1))
                new_y = max(0, min(new_y, self.world.height - 1))
            
            # Consume energy for movement
            movement_cost = self.movement_energy_cost * steps
            if self.energy >= movement_cost:
                self.energy -= movement_cost
                self.x = new_x
                self.y = new_y
                return True
        
        return False
    
    def find_nearest_energy_source(self, max_search_radius=None):
        """
        Find the nearest energy source (highly optimized using cached locations and limited search).
        
        Args:
            max_search_radius: Maximum distance to search (None = unlimited, for performance)
        
        Returns:
            (x, y) coordinates of nearest energy source, or None if none found
        """
        if not self.world.energy_locations:
            return None
        
        # Check if we're already on an energy source
        if (self.x, self.y) in self.world.energy_locations:
            if self.world.energy_grid[self.y][self.x] > 0:
                return (self.x, self.y)
        
        min_distance = float('inf')
        nearest = None
        
        # Cache current position
        my_x, my_y = self.x, self.y
        
        # Limit search radius for performance (default: 2x grid diagonal, or configurable)
        if max_search_radius is None:
            # Use a reasonable default based on grid size
            max_search_radius = (self.world.width + self.world.height) * 0.5
        
        # Only check cells that have energy (using cached set)
        # Quick distance-based filtering (manhattan distance for speed)
        for x, y in self.world.energy_locations:
            # Quick check if energy still exists (cache might be slightly stale)
            # Skip grid lookup if we trust the cache (slight optimization)
            energy = self.world.energy_grid[y][x]
            if energy <= 0:
                continue
            
            # Quick manhattan distance check for early rejection
            dx = abs(x - my_x)
            dy = abs(y - my_y)
            if self.world.wraparound:
                if dx > self.world.width / 2:
                    dx = self.world.width - dx
                if dy > self.world.height / 2:
                    dy = self.world.height - dy
            
            manhattan_dist = dx + dy
            if manhattan_dist > max_search_radius * 1.5:  # Conservative estimate
                continue
            
            # Calculate actual distance
            distance = self.world.distance(my_x, my_y, x, y)
            
            # Skip if beyond max radius
            if distance > max_search_radius:
                continue
            
            if distance < min_distance:
                min_distance = distance
                nearest = (x, y)
                # Early exit if we found very close energy (within 2 cells)
                if distance <= 2.0:
                    return nearest
        
        return nearest
    
    def reproduce(self, mutation_probability, mutation_variance, can_mutate=True):
        """
        Attempt to reproduce, creating offspring.
        
        Args:
            mutation_probability: Probability of mutation
            mutation_variance: Variance for mutations
            can_mutate: Whether mutations are allowed (False if at max living mutations limit)
        
        Returns:
            List of new Organism objects, or empty list if reproduction fails
        """
        # Check if organism has enough energy
        if self.energy < self.min_reproduction_energy:
            return []
        
        # Calculate reproduction probability based on energy
        # Higher energy = higher probability
        energy_ratio = (self.energy - self.min_reproduction_energy) / (
            self.max_energy - self.min_reproduction_energy
        )
        energy_ratio = max(0, min(1, energy_ratio))
        reproduction_probability = energy_ratio * 0.5  # Scale to reasonable probability
        
        if random.random() > reproduction_probability:
            return []
        
        # Determine number of offspring based on energy level
        # More energy = more offspring (scales from min_offspring to max_offspring)
        # Use energy_ratio to interpolate between min and max
        # Add some randomness for variation
        base_offspring = self.min_offspring + (self.max_offspring - self.min_offspring) * energy_ratio
        # Add small random variation (±0.5, then round)
        num_offspring = max(self.min_offspring, min(self.max_offspring, 
            int(base_offspring + random.uniform(-0.5, 0.5))))
        offspring = []
        
        # Check if mutation occurs (only if mutations are allowed)
        new_species = None
        if can_mutate:
            new_species = self.species.mutate(mutation_probability, mutation_variance)
        if new_species:
            species_to_use = new_species
        else:
            species_to_use = self.species
        
        # Create offspring
        for _ in range(num_offspring):
            # Offspring start near parent
            offset_x = random.randint(-1, 1)
            offset_y = random.randint(-1, 1)
            child_x = (self.x + offset_x) % self.world.width if self.world.wraparound else max(0, min(self.x + offset_x, self.world.width - 1))
            child_y = (self.y + offset_y) % self.world.height if self.world.wraparound else max(0, min(self.y + offset_y, self.world.height - 1))
            
            child = Organism(child_x, child_y, species_to_use, self.world)
            offspring.append(child)
        
        # Parent loses energy from reproduction
        self.energy -= self.min_reproduction_energy * 0.5
        
        return offspring
    
    def fight(self, opponents):
        """
        Fight with other organisms at the same location.
        
        Args:
            opponents: List of other Organism objects
        
        Returns:
            True if this organism wins, False otherwise
        """
        if not opponents:
            return True
        
        all_organisms = [self] + opponents
        total_power = sum(org.power for org in all_organisms)
        
        if total_power == 0:
            # Random if all have zero power
            return random.random() < 1.0 / len(all_organisms)
        
        # Probability based on power (higher power = higher probability)
        # Use power difference from average
        avg_power = total_power / len(all_organisms)
        power_diff = self.power - avg_power
        
        # Convert power difference to probability (sigmoid-like function)
        # Higher power difference = higher win probability
        win_probability = 0.5 + (power_diff / (avg_power + 1)) * 0.5
        win_probability = max(0.1, min(0.9, win_probability))  # Clamp between 10% and 90%
        
        return random.random() < win_probability
    
    def die(self):
        """
        Handle organism death, leaving energy at death location.
        
        Returns:
            Amount of energy left at death location
        """
        energy_left = self.energy
        self.energy = 0
        return energy_left
    
    def is_alive(self):
        """Check if organism is still alive."""
        return self.energy > 0 and self.age < self.max_age
    
    def update(self, random_death_probability):
        """
        Update organism for one time step.
        
        Args:
            random_death_probability: Probability of random death
        
        Returns:
            True if organism is still alive, False if dead
        """
        self.age += 1
        
        # Check for death conditions
        if self.energy <= 0:
            return False
        
        if self.age >= self.max_age:
            return False
        
        if random.random() < random_death_probability:
            return False
        
        # Update energy (power maintenance cost)
        self.update_energy()
        
        return self.is_alive()

