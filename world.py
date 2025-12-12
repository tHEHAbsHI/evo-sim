"""
World/Grid system for spatial management of organisms and energy.
"""

import random
import config


class World:
    """Manages the grid-based world with organisms and energy resources."""
    
    def __init__(self, width, height, wraparound=False):
        """
        Initialize the world.
        
        Args:
            width: Grid width
            height: Grid height
            wraparound: Whether the world wraps around (toroidal)
        """
        self.width = width
        self.height = height
        self.wraparound = wraparound
        
        # Grid: each cell contains a list of organisms
        self.grid = [[[] for _ in range(width)] for _ in range(height)]
        
        # Energy grid: amount of energy at each cell
        self.energy_grid = [[0.0 for _ in range(width)] for _ in range(height)]
        
        # Cache of energy locations for fast lookup (set of (x, y) tuples)
        self.energy_locations = set()
        
        # All organisms (for easy iteration)
        self.organisms = []
    
    def add_organism(self, organism):
        """Add an organism to the world."""
        self.organisms.append(organism)
        self.grid[organism.y][organism.x].append(organism)
    
    def remove_organism(self, organism):
        """Remove an organism from the world."""
        if organism in self.organisms:
            self.organisms.remove(organism)
        if organism in self.grid[organism.y][organism.x]:
            self.grid[organism.y][organism.x].remove(organism)
    
    def move_organism(self, organism, old_x, old_y, new_x, new_y):
        """Move an organism from one cell to another."""
        if organism in self.grid[old_y][old_x]:
            self.grid[old_y][old_x].remove(organism)
        self.grid[new_y][new_x].append(organism)
    
    def get_organisms_at(self, x, y):
        """Get all organisms at a specific cell."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.grid[y][x].copy()
        return []
    
    def get_energy(self, x, y):
        """Get energy amount at a specific cell."""
        if 0 <= x < self.width and 0 <= y < self.height:
            return self.energy_grid[y][x]
        return 0.0
    
    def add_energy(self, x, y, amount):
        """Add energy to a specific cell."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.energy_grid[y][x] += amount
            if self.energy_grid[y][x] > 0:
                self.energy_locations.add((x, y))
    
    def consume_energy(self, x, y, amount):
        """
        Consume energy from a specific cell.
        
        Returns:
            Amount actually consumed (may be less than requested)
        """
        if 0 <= x < self.width and 0 <= y < self.height:
            available = self.energy_grid[y][x]
            consumed = min(amount, available)
            self.energy_grid[y][x] -= consumed
            # Update energy locations cache
            if self.energy_grid[y][x] <= 0:
                self.energy_locations.discard((x, y))
            return consumed
        return 0.0
    
    def distance(self, x1, y1, x2, y2):
        """
        Calculate distance between two points, handling wraparound if enabled.
        
        Args:
            x1, y1: First point coordinates
            x2, y2: Second point coordinates
        
        Returns:
            Distance between points
        """
        if self.wraparound:
            # Calculate wraparound distance
            dx = abs(x2 - x1)
            dy = abs(y2 - y1)
            
            # Check if wraparound is shorter
            if dx > self.width / 2:
                dx = self.width - dx
            if dy > self.height / 2:
                dy = self.height - dy
            
            return (dx**2 + dy**2)**0.5
        else:
            # Standard Euclidean distance
            return ((x2 - x1)**2 + (y2 - y1)**2)**0.5
    
    def initialize_energy(self, density, energy_amount):
        """
        Initialize energy resources randomly based on density.
        
        Args:
            density: Density factor (0 to 1) - probability of energy at each cell
            energy_amount: Amount of energy per deposit
        """
        self.energy_locations.clear()
        for y in range(self.height):
            for x in range(self.width):
                if random.random() < density:
                    self.energy_grid[y][x] = energy_amount
                    self.energy_locations.add((x, y))
    
    def spawn_random_energy(self, probability, energy_amount):
        """
        Randomly spawn energy at cells.
        
        Args:
            probability: Probability per cell per time step
            energy_amount: Amount of energy to spawn
        """
        # Only spawn on a subset of cells for performance (sample approach)
        num_cells = self.width * self.height
        cells_to_check = max(1, int(num_cells * probability * 10))  # Check more cells than needed
        for _ in range(cells_to_check):
            x = random.randint(0, self.width - 1)
            y = random.randint(0, self.height - 1)
            if random.random() < probability:
                self.energy_grid[y][x] += energy_amount
                self.energy_locations.add((x, y))
    
    def update_organism_positions(self):
        """
        Update grid positions for all organisms (call after movement).
        Optimized: only clear and rebuild if needed, otherwise just update moved organisms.
        """
        # For now, rebuild grid (simple and correct)
        # Could be optimized further by tracking which cells changed
        self.grid = [[[] for _ in range(self.width)] for _ in range(self.height)]
        
        # Re-add organisms to grid
        for organism in self.organisms:
            if 0 <= organism.x < self.width and 0 <= organism.y < self.height:
                self.grid[organism.y][organism.x].append(organism)
    
    def cleanup_energy_locations(self):
        """
        Remove stale entries from energy_locations cache.
        This should be called periodically to keep the cache accurate and small.
        """
        # Remove locations that no longer have energy
        stale_locations = []
        for x, y in self.energy_locations:
            if self.energy_grid[y][x] <= 0:
                stale_locations.append((x, y))
        
        for loc in stale_locations:
            self.energy_locations.discard(loc)

