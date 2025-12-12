"""
Visualization system for the evolutionary simulation using Pygame.
"""

import pygame
import colorsys
import config
from species import Species


class Visualizer:
    """Handles rendering of the simulation."""
    
    def __init__(self, simulation):
        """
        Initialize the visualizer.
        
        Args:
            simulation: Simulation object to visualize
        """
        self.simulation = simulation
        self.screen = None
        self.species_colors = {}  # species_id -> color
        
        # Calculate cell size based on simulation area
        self.update_cell_size()
    
    def update_cell_size(self):
        """Update cell size based on current world dimensions."""
        self.cell_width = config.SIMULATION_WIDTH // self.simulation.world.width
        self.cell_height = config.SIMULATION_HEIGHT // self.simulation.world.height
    
    def initialize_display(self):
        """Initialize Pygame display."""
        pygame.init()
        self.screen = pygame.display.set_mode((config.WINDOW_WIDTH, config.WINDOW_HEIGHT))
        pygame.display.set_caption("Evolutionary Trait Simulation")
    
    def get_species_color(self, species_id):
        """
        Get or generate a color for a species.
        
        Args:
            species_id: Species ID
        
        Returns:
            RGB color tuple
        """
        if species_id not in self.species_colors:
            # Check if species has a custom color set
            species = self.simulation.species_dict.get(species_id)
            if species and species.color:
                self.species_colors[species_id] = species.color
            else:
                # Generate a unique color based on species ID
                # Use HSV color space for better color distribution
                hue = (species_id * 137.508) % 360  # Golden angle for good distribution
                saturation = 0.7
                value = 0.9
                
                # Convert HSV to RGB
                rgb = colorsys.hsv_to_rgb(hue / 360, saturation, value)
                self.species_colors[species_id] = tuple(int(c * 255) for c in rgb)
        else:
            # Check if species color has been updated
            species = self.simulation.species_dict.get(species_id)
            if species and species.color and species.color != self.species_colors[species_id]:
                self.species_colors[species_id] = species.color
        
        return self.species_colors[species_id]
    
    def draw_simulation(self):
        """Draw the simulation grid (left 800px)."""
        # Set clipping rectangle to only draw in simulation area
        old_clip = self.screen.get_clip()
        simulation_rect = pygame.Rect(0, 0, config.SIMULATION_WIDTH, config.SIMULATION_HEIGHT)
        self.screen.set_clip(simulation_rect)
        
        # Clear simulation area
        pygame.draw.rect(self.screen, (20, 20, 20), simulation_rect)
        
        # Draw energy deposits as points (optimized - only iterate through energy_locations)
        max_energy = config.DEFAULT_ENERGY_AMOUNT * 2
        # Use cached energy_locations set instead of iterating all cells
        for x, y in self.simulation.world.energy_locations:
            energy = self.simulation.world.energy_grid[y][x]
            if energy > 0:  # Double-check (cache might be slightly stale)
                # Draw energy as a point (small circle)
                center_x = int(x * self.cell_width + self.cell_width / 2)
                center_y = int(y * self.cell_height + self.cell_height / 2)
                # Point size based on energy amount
                point_size = max(1, min(4, int((energy / max_energy) * 4)))
                color = (0, 255, 0)  # Green for energy
                pygame.draw.circle(self.screen, color, (center_x, center_y), point_size)
        
        # Draw organisms as blocks (rectangles) - optimized
        # Pre-calculate common values
        block_width = max(2, self.cell_width - 1)
        block_height = max(2, self.cell_height - 1)
        
        for organism in self.simulation.world.organisms:
            if organism.is_alive():
                color = self.get_species_color(organism.species.id)
                
                # Draw organism as a block (rectangle)
                block_x = int(organism.x * self.cell_width)
                block_y = int(organism.y * self.cell_height)
                
                rect = pygame.Rect(block_x, block_y, block_width, block_height)
                pygame.draw.rect(self.screen, color, rect)
                
                # Only draw border if low energy (skip for most organisms)
                energy_ratio = organism.energy / organism.max_energy
                if energy_ratio < 0.3:
                    # Low energy - draw darker border
                    border_color = tuple(max(0, c - 50) for c in color)
                    pygame.draw.rect(self.screen, border_color, rect, 1)
        
        # Restore clipping rectangle
        self.screen.set_clip(old_clip)
    
    def update(self):
        """Update the display - only draws simulation area."""
        if self.screen:
            self.draw_simulation()
            # Don't call display.flip() here - let main loop handle it

