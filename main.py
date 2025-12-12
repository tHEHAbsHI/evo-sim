"""
Main application for the Evolutionary Trait Simulation.
"""

import pygame
import pygame_gui
import sys
import os
import json
from datetime import datetime
import config
from simulation import Simulation
from species import Species
from visualization import Visualizer


class SimulationApp:
    """Main application class managing the simulation and UI."""
    
    def __init__(self):
        """Initialize the application."""
        pygame.init()
        
        # Create simulation
        self.simulation = Simulation(
            width=config.DEFAULT_GRID_WIDTH,
            height=config.DEFAULT_GRID_HEIGHT,
            wraparound=config.DEFAULT_WRAPAROUND
        )
        
        # Create visualizer
        self.visualizer = Visualizer(self.simulation)
        self.visualizer.initialize_display()
        
        # Initial species list (must be before setup_ui)
        self.initial_species_list = []
        self.species_populations = {}  # species_id -> population count
        self.current_species_index = -1  # Index of currently selected species for editing
        self.current_species_id = None  # ID of currently selected species (for mutated species)
        self.editing_mutated_species = False  # Whether we're editing a mutated species
        self.species_ui_elements = {}  # UI elements for species configuration
        self.species_population_ui = {}  # UI elements for per-species population controls
        
        # Report display
        self.showing_report = False
        self.report_data = None
        
        # Create UI manager with theme
        self.ui_manager = pygame_gui.UIManager(
            (config.WINDOW_WIDTH, config.WINDOW_HEIGHT),
            theme_path=None  # Use default theme
        )
        
        # UI elements
        self.ui_elements = {}
        self.setup_ui()
        
        # Clock for frame rate
        self.clock = pygame.time.Clock()
        self.simulation_speed = config.DEFAULT_SIMULATION_SPEED
    
    def setup_ui(self):
        """Set up the pygame_gui interface."""
        y_offset = 10
        element_height = 25
        spacing = 3
        panel_width = 580  # Match new dashboard width (600 - margins)
        
        # Simulation Controls (compact)
        self.ui_elements['start_btn'] = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 10, y_offset, 75, element_height),
            text='Start',
            manager=self.ui_manager
        )
        
        self.ui_elements['pause_btn'] = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 95, y_offset, 75, element_height),
            text='Pause',
            manager=self.ui_manager
        )
        self.ui_elements['pause_btn'].disable()
        
        self.ui_elements['stop_btn'] = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 180, y_offset, 75, element_height),
            text='Stop',
            manager=self.ui_manager
        )
        self.ui_elements['stop_btn'].disable()
        
        self.ui_elements['reset_btn'] = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 265, y_offset, 75, element_height),
            text='Reset',
            manager=self.ui_manager
        )
        
        self.ui_elements['save_btn'] = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 350, y_offset, 70, element_height),
            text='Save',
            manager=self.ui_manager
        )
        y_offset += element_height + spacing * 2
        
        # Create scrollable container for species config
        self.ui_elements['species_scroll'] = pygame_gui.elements.UIScrollingContainer(
            relative_rect=pygame.Rect(
                config.SIMULATION_WIDTH + 10, y_offset,
                panel_width, 300
            ),
            manager=self.ui_manager
        )
        scroll_y = 5
        
        # Species Management Header
        label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(5, scroll_y, 370, element_height),
            text='Species Configuration',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += element_height + spacing
        
        # Add/Remove buttons row
        self.ui_elements['add_species_btn'] = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(5, scroll_y, 140, element_height),
            text='+ Add Species',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        
        self.ui_elements['remove_species_btn'] = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(150, scroll_y, 140, element_height),
            text='- Remove Selected',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        
        scroll_y += element_height + spacing * 2
        
        # Species list display with individual population controls
        species_list_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(5, scroll_y, 200, element_height),
            text='Species List:',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += element_height + spacing
        
        # Container for species list items (will be populated dynamically)
        self.ui_elements['species_list_container'] = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(5, scroll_y, panel_width - 10, 150),
            starting_height=1,
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += 155 + spacing
        
        # Species selector dropdown (for editing coefficients)
        selector_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(5, scroll_y, 200, element_height),
            text='Edit Species:',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += element_height + spacing
        
        self.ui_elements['species_selector'] = pygame_gui.elements.UIDropDownMenu(
            relative_rect=pygame.Rect(5, scroll_y, panel_width - 10, element_height),
            options_list=['No species'],
            starting_option='No species',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += element_height + spacing * 2
        
        # Selection coefficients panel (will be populated when species is selected)
        self.ui_elements['coeff_label'] = pygame_gui.elements.UITextBox(
            relative_rect=pygame.Rect(5, scroll_y, panel_width - 10, element_height + 5),
            html_text='<b>Selection Coefficients:</b>',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += element_height + spacing
        
        # Create sliders for each selection coefficient
        self.species_ui_elements = {}
        for i, (coeff_name, default_value) in enumerate(config.SELECTION_COEFFICIENTS.items()):
            # Shorten long names for display
            display_name = coeff_name.replace('_', ' ').title()
            if len(display_name) > 20:
                display_name = display_name[:17] + '...'
            
            label = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(5, scroll_y, 170, element_height),
                text=display_name + ':',
                manager=self.ui_manager,
                container=self.ui_elements['species_scroll']
            )
            
            slider = pygame_gui.elements.UIHorizontalSlider(
                relative_rect=pygame.Rect(180, scroll_y, 140, element_height),
                start_value=default_value,
                value_range=(-10.0, 10.0),
                manager=self.ui_manager,
                container=self.ui_elements['species_scroll']
            )
            
            value_label = pygame_gui.elements.UILabel(
                relative_rect=pygame.Rect(325, scroll_y, 45, element_height),
                text='0.0',
                manager=self.ui_manager,
                container=self.ui_elements['species_scroll']
            )
            
            self.species_ui_elements[coeff_name] = {
                'slider': slider,
                'label': value_label
            }
            scroll_y += element_height + spacing
        
        # Color Configuration
        scroll_y += spacing * 2
        self.ui_elements['color_label'] = pygame_gui.elements.UITextBox(
            relative_rect=pygame.Rect(5, scroll_y, panel_width - 10, element_height + 5),
            html_text='<b>Species Color (RGB):</b>',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += element_height + spacing
        
        # Red slider
        color_label_r = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(5, scroll_y, 30, element_height),
            text='R:',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        self.ui_elements['color_r_slider'] = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(40, scroll_y, 150, element_height),
            start_value=128,
            value_range=(0, 255),
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        self.ui_elements['color_r_label'] = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(195, scroll_y, 40, element_height),
            text='128',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += element_height + spacing
        
        # Green slider
        color_label_g = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(5, scroll_y, 30, element_height),
            text='G:',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        self.ui_elements['color_g_slider'] = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(40, scroll_y, 150, element_height),
            start_value=128,
            value_range=(0, 255),
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        self.ui_elements['color_g_label'] = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(195, scroll_y, 40, element_height),
            text='128',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += element_height + spacing
        
        # Blue slider
        color_label_b = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(5, scroll_y, 30, element_height),
            text='B:',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        self.ui_elements['color_b_slider'] = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(40, scroll_y, 150, element_height),
            start_value=128,
            value_range=(0, 255),
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        self.ui_elements['color_b_label'] = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(195, scroll_y, 40, element_height),
            text='128',
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        scroll_y += element_height + spacing
        
        # Color preview - position it next to the sliders, aligned with R slider
        # Calculate position relative to where R slider starts
        r_slider_y = scroll_y - element_height * 3 - spacing * 2
        self.ui_elements['color_preview'] = pygame_gui.elements.UIPanel(
            relative_rect=pygame.Rect(240, r_slider_y, 100, element_height * 3 + spacing * 2),
            starting_height=1,
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        # Create a surface for color preview
        self.color_preview_surface = None
        
        # Update scroll container height
        self.ui_elements['species_scroll'].set_scrollable_area_dimensions((panel_width, scroll_y + 10))
        y_offset += 310
        
        # Grid Settings (compact)
        label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 10, y_offset, 200, element_height),
            text='<b>Grid:</b> W:',
            manager=self.ui_manager
        )
        
        self.ui_elements['grid_width'] = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 80, y_offset, 50, element_height),
            manager=self.ui_manager
        )
        self.ui_elements['grid_width'].set_text(str(config.DEFAULT_GRID_WIDTH))
        
        label2 = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 135, y_offset, 30, element_height),
            text='H:',
            manager=self.ui_manager
        )
        
        self.ui_elements['grid_height'] = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 165, y_offset, 50, element_height),
            manager=self.ui_manager
        )
        self.ui_elements['grid_height'].set_text(str(config.DEFAULT_GRID_HEIGHT))
        
        self.ui_elements['wraparound'] = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 220, y_offset, 120, element_height),
            text='Wrap: Off',
            manager=self.ui_manager
        )
        y_offset += element_height + spacing * 2
        
        # Evolution Settings (compact)
        label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 10, y_offset, 120, element_height),
            text='Mutation:',
            manager=self.ui_manager
        )
        
        self.ui_elements['mutation_prob'] = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 135, y_offset, 120, element_height),
            start_value=config.DEFAULT_MUTATION_PROBABILITY,
            value_range=(0.0, 0.1),
            manager=self.ui_manager
        )
        y_offset += element_height + spacing
        
        label2 = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 10, y_offset, 120, element_height),
            text='Random Death:',
            manager=self.ui_manager
        )
        
        self.ui_elements['random_death_prob'] = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 135, y_offset, 120, element_height),
            start_value=config.DEFAULT_RANDOM_DEATH_PROBABILITY,
            value_range=(0.0, 0.01),
            manager=self.ui_manager
        )
        y_offset += element_height + spacing * 2
        
        # Energy Settings (compact)
        label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 10, y_offset, 120, element_height),
            text='Energy Density:',
            manager=self.ui_manager
        )
        
        self.ui_elements['energy_density'] = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 135, y_offset, 120, element_height),
            start_value=config.DEFAULT_ENERGY_DENSITY,
            value_range=(0.0, 1.0),
            manager=self.ui_manager
        )
        y_offset += element_height + spacing
        
        label2 = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 10, y_offset, 120, element_height),
            text='Spawn Rate:',
            manager=self.ui_manager
        )
        
        self.ui_elements['energy_spawn_rate'] = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 135, y_offset, 120, element_height),
            start_value=config.DEFAULT_ENERGY_SPAWN_RATE,
            value_range=(0.0, 0.1),
            manager=self.ui_manager
        )
        y_offset += element_height + spacing * 2
        
        # Simulation Speed
        label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 10, y_offset, 120, element_height),
            text='Speed:',
            manager=self.ui_manager
        )
        
        self.ui_elements['sim_speed'] = pygame_gui.elements.UIHorizontalSlider(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 135, y_offset, 120, element_height),
            start_value=1,
            value_range=(1, 10),
            manager=self.ui_manager
        )
        y_offset += element_height + spacing * 2
        
        # Batch Processing
        batch_label = pygame_gui.elements.UILabel(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 10, y_offset, 120, element_height),
            text='Batch Steps:',
            manager=self.ui_manager
        )
        
        self.ui_elements['batch_steps'] = pygame_gui.elements.UITextEntryLine(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 135, y_offset, 80, element_height),
            manager=self.ui_manager
        )
        self.ui_elements['batch_steps'].set_text('100')
        
        self.ui_elements['run_batch_btn'] = pygame_gui.elements.UIButton(
            relative_rect=pygame.Rect(config.SIMULATION_WIDTH + 220, y_offset, 100, element_height),
            text='Run Batch',
            manager=self.ui_manager
        )
        y_offset += element_height + spacing * 2
        
        # Statistics Display - make it scrollable
        stats_height = config.WINDOW_HEIGHT - y_offset - 10
        self.ui_elements['stats_scroll'] = pygame_gui.elements.UIScrollingContainer(
            relative_rect=pygame.Rect(
                config.SIMULATION_WIDTH + 10, y_offset,
                panel_width, stats_height
            ),
            manager=self.ui_manager
        )
        
        self.ui_elements['stats_text'] = pygame_gui.elements.UITextBox(
            relative_rect=pygame.Rect(
                5, 5,
                panel_width - 10, 500  # Large height for scrolling
            ),
            html_text='<b>Statistics</b><br>Not started',
            manager=self.ui_manager,
            container=self.ui_elements['stats_scroll']
        )
        self.ui_elements['stats_scroll'].set_scrollable_area_dimensions((panel_width, 510))
        
        # Update species selector
        self.update_species_selector()
    
    def add_initial_species(self):
        """Add a default initial species."""
        default_species = Species(name="Default", selection_coefficients={key: 0.0 for key in config.SELECTION_COEFFICIENTS.keys()})
        self.initial_species_list.append(default_species)
        self.update_species_selector()
        self.select_species(len(self.initial_species_list) - 1)
        return default_species
    
    def update_species_selector(self):
        """Update the species dropdown and list display with current species."""
        # Clear existing population UI elements
        for ui_elements in self.species_population_ui.values():
            for element in ui_elements.values():
                if hasattr(element, 'kill'):
                    element.kill()
        self.species_population_ui.clear()
        
        # Update species list with population controls
        if not self.initial_species_list:
            options = ['No species']
            self.current_species_index = -1
            self.ui_elements['species_list_container'].set_dimensions((570, 30))
        else:
            # Create UI elements for each species with population control
            list_y = 5
            for i, species in enumerate(self.initial_species_list):
                # Initialize population if not set
                if species.id not in self.species_populations:
                    self.species_populations[species.id] = 50
                
                # Species name label
                marker = '✓' if i == self.current_species_index else '○'
                name_label = pygame_gui.elements.UILabel(
                    relative_rect=pygame.Rect(5, list_y, 200, 25),
                    text=f'{marker} {i+1}. {species.name}',
                    manager=self.ui_manager,
                    container=self.ui_elements['species_list_container']
                )
                
                # Population label
                pop_label = pygame_gui.elements.UILabel(
                    relative_rect=pygame.Rect(210, list_y, 50, 25),
                    text='Pop:',
                    manager=self.ui_manager,
                    container=self.ui_elements['species_list_container']
                )
                
                # Population input
                pop_input = pygame_gui.elements.UITextEntryLine(
                    relative_rect=pygame.Rect(265, list_y, 60, 25),
                    manager=self.ui_manager,
                    container=self.ui_elements['species_list_container']
                )
                pop_input.set_text(str(self.species_populations[species.id]))
                
                self.species_population_ui[species.id] = {
                    'name_label': name_label,
                    'pop_label': pop_label,
                    'pop_input': pop_input
                }
                
                list_y += 30
            
            # Build options list including mutated species from simulation
            options = [f"{i+1}. {species.name}" for i, species in enumerate(self.initial_species_list)]
            
            # Add mutated species from simulation (if running)
            if hasattr(self, 'simulation') and self.simulation.species_dict:
                mutated_species_list = []
                for species_id, species in self.simulation.species_dict.items():
                    if species.mutation_index > 0:  # It's a mutated species
                        mutated_species_list.append((species_id, species))
                
                # Sort mutated species by parent and mutation index
                mutated_species_list.sort(key=lambda x: (x[1].parent_species_id or 0, x[1].mutation_index))
                for species_id, species in mutated_species_list:
                    options.append(f"M{species.mutation_index}. {species.name}")
            
            if self.current_species_index < 0 or self.current_species_index >= len(self.initial_species_list):
                self.current_species_index = 0
            
            # Update container height
            container_height = len(self.initial_species_list) * 30 + 10
            self.ui_elements['species_list_container'].set_dimensions((570, container_height))
        
        # Update dropdown - position is calculated from layout:
        # Header (25) + spacing (3) + buttons (25) + spacing (3) + list label (25) + spacing (3) + list container (variable) + spacing (3) + edit label (25) + spacing (3)
        list_container_height = len(self.initial_species_list) * 30 + 10 if self.initial_species_list else 10
        dropdown_y = 25 + 3 + 25 + 3 + 25 + 3 + list_container_height + 3 + 25 + 3
        self.ui_elements['species_selector'].kill()
        
        # Determine starting option
        starting_option = 'No species'
        if self.editing_mutated_species and self.current_species_id:
            # Find the option for the mutated species
            species = self.simulation.species_dict.get(self.current_species_id)
            if species:
                starting_option = f"M{species.mutation_index}. {species.name}"
        elif self.current_species_index >= 0 and self.current_species_index < len(options):
            starting_option = options[self.current_species_index]
        
        self.ui_elements['species_selector'] = pygame_gui.elements.UIDropDownMenu(
            relative_rect=pygame.Rect(5, dropdown_y, 570, 25),
            options_list=options,
            starting_option=starting_option,
            manager=self.ui_manager,
            container=self.ui_elements['species_scroll']
        )
        
        # Select appropriate species based on current state
        if self.editing_mutated_species and self.current_species_id:
            self.select_species(self.current_species_id, is_mutated=True)
        elif self.current_species_index >= 0 and self.current_species_index < len(self.initial_species_list):
            self.select_species(self.current_species_index, is_mutated=False)
    
    def select_species(self, index_or_id, is_mutated=False):
        """
        Select a species and update the coefficient sliders and color.
        
        Args:
            index_or_id: Index in initial_species_list, or species_id if is_mutated=True
            is_mutated: Whether this is a mutated species
        """
        if is_mutated:
            # Selecting a mutated species
            species = self.simulation.species_dict.get(index_or_id)
            if not species:
                return
            self.current_species_id = index_or_id
            self.current_species_index = -1
            self.editing_mutated_species = True
        else:
            # Selecting an initial species
            if index_or_id < 0 or index_or_id >= len(self.initial_species_list):
                return
            self.current_species_index = index_or_id
            species = self.initial_species_list[index_or_id]
            self.current_species_id = None
            self.editing_mutated_species = False
        
        # Update sliders to match species coefficients
        for coeff_name, ui_elements in self.species_ui_elements.items():
            value = species.selection_coefficients.get(coeff_name, 0.0)
            ui_elements['slider'].set_current_value(value)
            ui_elements['label'].set_text(f"{value:.1f}")
        
        # Update color sliders
        if species.color:
            r, g, b = species.color
        else:
            # Generate default color if not set
            import colorsys
            hue = (species.id * 137.508) % 360
            rgb = colorsys.hsv_to_rgb(hue / 360, 0.7, 0.9)
            r, g, b = tuple(int(c * 255) for c in rgb)
            # Set the color on the species if it doesn't have one
            species.color = (r, g, b)
        
        self.ui_elements['color_r_slider'].set_current_value(r)
        self.ui_elements['color_r_label'].set_text(str(int(r)))
        self.ui_elements['color_g_slider'].set_current_value(g)
        self.ui_elements['color_g_label'].set_text(str(int(g)))
        self.ui_elements['color_b_slider'].set_current_value(b)
        self.ui_elements['color_b_label'].set_text(str(int(b)))
        
        # Update color preview
        self.update_color_preview()
        
        # Update visualizer's color cache
        if species.id in self.visualizer.species_colors:
            self.visualizer.species_colors[species.id] = (r, g, b)
    
    def update_species_from_ui(self):
        """Update the currently selected species from UI sliders."""
        if self.editing_mutated_species:
            if self.current_species_id is None:
                return
            species = self.simulation.species_dict.get(self.current_species_id)
            if not species:
                return
        else:
            if self.current_species_index < 0 or self.current_species_index >= len(self.initial_species_list):
                return
            species = self.initial_species_list[self.current_species_index]
        
        # Update selection coefficients
        for coeff_name, ui_elements in self.species_ui_elements.items():
            value = ui_elements['slider'].get_current_value()
            species.selection_coefficients[coeff_name] = value
            ui_elements['label'].set_text(f"{value:.1f}")
        
        # Update color
        r = int(self.ui_elements['color_r_slider'].get_current_value())
        g = int(self.ui_elements['color_g_slider'].get_current_value())
        b = int(self.ui_elements['color_b_slider'].get_current_value())
        species.color = (r, g, b)
        
        # Update visualizer's color cache
        if species.id in self.visualizer.species_colors:
            self.visualizer.species_colors[species.id] = (r, g, b)
    
    def update_color_preview(self):
        """Update the color preview panel."""
        # Check if we have a valid species selected
        if self.editing_mutated_species:
            if self.current_species_id is None:
                return
        else:
            if self.current_species_index < 0 or self.current_species_index >= len(self.initial_species_list):
                return
        
        r = int(self.ui_elements['color_r_slider'].get_current_value())
        g = int(self.ui_elements['color_g_slider'].get_current_value())
        b = int(self.ui_elements['color_b_slider'].get_current_value())
        
        # Update preview panel - fill the image surface
        preview_panel = self.ui_elements['color_preview']
        if preview_panel.image is not None:
            preview_panel.image.fill((r, g, b))
            preview_panel.set_image(preview_panel.image)
    
    def save_statistics(self):
        """Save current simulation statistics to a file in the runs directory."""
        # Create runs directory if it doesn't exist
        runs_dir = "runs"
        if not os.path.exists(runs_dir):
            os.makedirs(runs_dir)
        
        # Get current statistics
        stats = self.simulation.get_statistics()
        report = self.simulation.get_end_report()
        
        # Create filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = os.path.join(runs_dir, f"run_{timestamp}.json")
        
        # Prepare data to save
        save_data = {
            'timestamp': timestamp,
            'simulation_stats': {
                'time_step': stats['time_step'],
                'total_organisms': stats['total_organisms'],
                'total_species': stats['total_species'],
                'total_mutations': stats['total_mutations'],
                'extinct_species': stats['extinct_species'],
                'living_mutations': stats.get('living_mutations', 0),
            },
            'species_data': []
        }
        
        # Add detailed species information
        for species_id, species in self.simulation.species_dict.items():
            population = self.simulation.species_populations.get(species_id, 0)
            species_info = {
                'id': species_id,
                'name': species.name,
                'population': population,
                'is_mutated': species.mutation_index > 0,
                'mutation_index': species.mutation_index,
                'parent_species_id': species.parent_species_id,
                'selection_coefficients': species.selection_coefficients.copy(),
                'color': species.color if species.color else None
            }
            save_data['species_data'].append(species_info)
        
        # Sort species by population (descending) for easier reading
        save_data['species_data'].sort(key=lambda x: x['population'], reverse=True)
        
        # Save to JSON file
        try:
            with open(filename, 'w') as f:
                json.dump(save_data, f, indent=2)
            print(f"Statistics saved to {filename}")
        except Exception as e:
            print(f"Error saving statistics: {e}")
    
    def initialize_simulation(self):
        """Initialize the simulation with current settings."""
        # Get grid size
        try:
            width = int(self.ui_elements['grid_width'].get_text())
            height = int(self.ui_elements['grid_height'].get_text())
        except ValueError:
            width = config.DEFAULT_GRID_WIDTH
            height = config.DEFAULT_GRID_HEIGHT
        
        # Get wraparound setting
        wraparound = self.simulation.world.wraparound
        
        # Reset simulation
        self.simulation.reset()
        self.simulation.world = self.simulation.world.__class__(width, height, wraparound)
        
        # Update visualizer
        self.visualizer.simulation = self.simulation
        self.visualizer.update_cell_size()
        
        # Add initial species with their individual populations
        if not self.initial_species_list:
            # Add default species if none specified
            default_species = self.add_initial_species()
            pop = self.species_populations.get(default_species.id, 50)
            self.simulation.add_initial_species(default_species, pop)
        else:
            # Add all species with their configured populations
            for species in self.initial_species_list:
                # Get population from UI or use stored value
                if species.id in self.species_population_ui:
                    try:
                        pop = int(self.species_population_ui[species.id]['pop_input'].get_text())
                        self.species_populations[species.id] = pop
                    except ValueError:
                        pop = self.species_populations.get(species.id, 50)
                else:
                    pop = self.species_populations.get(species.id, 50)
                
                if pop > 0:
                    self.simulation.add_initial_species(species, pop)
        
        # Initialize energy
        energy_density = self.ui_elements['energy_density'].get_current_value()
        self.simulation.initialize_energy(energy_density, config.DEFAULT_ENERGY_AMOUNT)
        
        # Set simulation parameters
        self.simulation.mutation_probability = self.ui_elements['mutation_prob'].get_current_value()
        self.simulation.random_death_probability = self.ui_elements['random_death_prob'].get_current_value()
        self.simulation.energy_spawn_rate = self.ui_elements['energy_spawn_rate'].get_current_value()
    
    def update_statistics(self):
        """Update the statistics display."""
        stats = self.simulation.get_statistics()
        
        stats_text = f"<b>Statistics</b><br>"
        stats_text += f"Time Step: {stats['time_step']}<br>"
        stats_text += f"Total Organisms: {stats['total_organisms']}<br>"
        stats_text += f"Total Species: {stats['total_species']}<br>"
        stats_text += f"Mutations: {stats['total_mutations']}<br>"
        stats_text += f"Extinct Species: {stats['extinct_species']}<br><br>"
        stats_text += f"<b>Species Populations:</b><br>"
        
        for species_id, count in stats['species_populations'].items():
            if count > 0:
                species = self.simulation.species_dict.get(species_id)
                if species:
                    stats_text += f"{species.name}: {count}<br>"
        
        # Only rebuild if content changed (performance optimization)
        if self.ui_elements['stats_text'].html_text != stats_text:
            self.ui_elements['stats_text'].html_text = stats_text
            self.ui_elements['stats_text'].rebuild()
    
    def show_report(self):
        """Display the end-of-simulation report."""
        if not self.report_data:
            return
        
        report = self.report_data
        report_text = "<b>END OF SIMULATION REPORT</b><br><br>"
        report_text += f"Total Time Steps: {report['time_steps']}<br>"
        report_text += f"Total Species Created: {report['total_species_created']}<br>"
        report_text += f"Initial Species: {report['initial_species_count']}<br>"
        report_text += f"Mutated Species: {report['mutated_species_count']}<br>"
        report_text += f"Total Mutations: {report['total_mutations']}<br>"
        report_text += f"Extinct Species: {report['extinct_species_count']}<br><br>"
        
        report_text += "<b>Surviving Species:</b><br>"
        for species_id, population in report['surviving_species'].items():
            details = report['species_details'][species_id]
            report_text += f"{details['name']}: {population} organisms"
            if details['is_mutated']:
                report_text += " (MUTATED)"
            report_text += "<br>"
        
        self.ui_elements['stats_text'].html_text = report_text
        self.ui_elements['stats_text'].rebuild()
        self.showing_report = True
    
    def handle_ui_event(self, event):
        """Handle UI events."""
        if event.type == pygame_gui.UI_BUTTON_PRESSED:
            if event.ui_element == self.ui_elements['start_btn']:
                if not self.simulation.running:
                    self.initialize_simulation()
                    self.simulation.start()
                    self.ui_elements['start_btn'].disable()
                    self.ui_elements['pause_btn'].enable()
                    self.ui_elements['stop_btn'].enable()
                    self.showing_report = False
            
            elif event.ui_element == self.ui_elements['pause_btn']:
                if self.simulation.running and not self.simulation.paused:
                    self.simulation.pause()
                    self.ui_elements['pause_btn'].set_text('Resume')
                elif self.simulation.paused:
                    self.simulation.resume()
                    self.ui_elements['pause_btn'].set_text('Pause')
            
            elif event.ui_element == self.ui_elements['stop_btn']:
                if self.simulation.running:
                    self.simulation.stop()
                    self.report_data = self.simulation.get_end_report()
                    self.show_report()
                    self.ui_elements['start_btn'].enable()
                    self.ui_elements['pause_btn'].disable()
                    self.ui_elements['stop_btn'].disable()
            
            elif event.ui_element == self.ui_elements['reset_btn']:
                self.simulation.reset()
                self.initial_species_list = []
                self.showing_report = False
                self.report_data = None
                self.ui_elements['start_btn'].enable()
                self.ui_elements['pause_btn'].disable()
                self.ui_elements['stop_btn'].disable()
                self.update_statistics()
            
            elif event.ui_element == self.ui_elements['save_btn']:
                self.save_statistics()
            
            elif event.ui_element == self.ui_elements['run_batch_btn']:
                # Run batch processing
                try:
                    num_steps = int(self.ui_elements['batch_steps'].get_text())
                    if num_steps > 0:
                        # Run the batch (this will run even if simulation is not "running")
                        stats = self.simulation.run_steps(num_steps)
                        # Update statistics display
                        self.update_statistics()
                except ValueError:
                    pass  # Invalid number
            
            elif event.ui_element == self.ui_elements['wraparound']:
                self.simulation.world.wraparound = not self.simulation.world.wraparound
                text = 'Wrap: On' if self.simulation.world.wraparound else 'Wrap: Off'
                self.ui_elements['wraparound'].set_text(text)
            
            elif event.ui_element == self.ui_elements['add_species_btn']:
                # Add a new species with default coefficients
                new_species = Species(name=f"Species_{len(self.initial_species_list) + 1}")
                self.initial_species_list.append(new_species)
                self.species_populations[new_species.id] = 50  # Default population
                self.current_species_index = len(self.initial_species_list) - 1
                self.update_species_selector()
            
            elif event.ui_element == self.ui_elements['remove_species_btn']:
                if self.initial_species_list and self.current_species_index >= 0:
                    # Remove the currently selected species
                    removed_species = self.initial_species_list.pop(self.current_species_index)
                    # Remove from populations dict
                    if removed_species.id in self.species_populations:
                        del self.species_populations[removed_species.id]
                    # Adjust index
                    if self.current_species_index >= len(self.initial_species_list):
                        self.current_species_index = len(self.initial_species_list) - 1
                    if self.current_species_index < 0 and self.initial_species_list:
                        self.current_species_index = 0
                    self.update_species_selector()
        
        elif event.type == pygame_gui.UI_DROP_DOWN_MENU_CHANGED:
            if event.ui_element == self.ui_elements['species_selector']:
                # Species selection changed
                selected_text = event.text
                if selected_text != 'No species':
                    # Check if it's a mutated species (starts with "M")
                    if selected_text.startswith('M'):
                        try:
                            # Extract mutation info from "M1. Species_name_mut1" format
                            parts = selected_text.split('.', 1)
                            species_name = parts[1].strip() if len(parts) > 1 else ""
                            
                            # Find the mutated species by name
                            for species_id, species in self.simulation.species_dict.items():
                                if species.name == species_name and species.mutation_index > 0:
                                    self.select_species(species_id, is_mutated=True)
                                    break
                        except (ValueError, IndexError):
                            pass
                    else:
                        # Regular initial species
                        try:
                            index = int(selected_text.split('.')[0]) - 1
                            if 0 <= index < len(self.initial_species_list):
                                self.select_species(index, is_mutated=False)
                        except (ValueError, IndexError):
                            pass
        
        elif event.type == pygame_gui.UI_HORIZONTAL_SLIDER_MOVED:
            # Check if it's a color slider
            if event.ui_element == self.ui_elements['color_r_slider']:
                self.ui_elements['color_r_label'].set_text(str(int(event.value)))
                self.update_species_from_ui()
            elif event.ui_element == self.ui_elements['color_g_slider']:
                self.ui_elements['color_g_label'].set_text(str(int(event.value)))
                self.update_species_from_ui()
            elif event.ui_element == self.ui_elements['color_b_slider']:
                self.ui_elements['color_b_label'].set_text(str(int(event.value)))
                self.update_species_from_ui()
            else:
                # Check if it's a species coefficient slider
                is_species_slider = False
                for coeff_name, ui_elements in self.species_ui_elements.items():
                    if event.ui_element == ui_elements['slider']:
                        # Update the label
                        ui_elements['label'].set_text(f"{event.value:.1f}")
                        # Update the species
                        self.update_species_from_ui()
                        is_species_slider = True
                        break
                
                # Update simulation parameters in real-time (if not a species slider)
                if not is_species_slider and self.simulation.running:
                    if event.ui_element == self.ui_elements['mutation_prob']:
                        self.simulation.mutation_probability = event.value
                    elif event.ui_element == self.ui_elements['random_death_prob']:
                        self.simulation.random_death_probability = event.value
                    elif event.ui_element == self.ui_elements['energy_spawn_rate']:
                        self.simulation.energy_spawn_rate = event.value
                    elif event.ui_element == self.ui_elements['sim_speed']:
                        self.simulation_speed = int(event.value)
    
    def run(self):
        """Run the main game loop."""
        running = True
        
        while running:
            time_delta = self.clock.tick(60) / 1000.0
            
            # Handle events
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                
                self.ui_manager.process_events(event)
                self.handle_ui_event(event)
            
            # Update simulation
            if self.simulation.running and not self.simulation.paused:
                # Use step() with num_steps parameter for efficiency
                self.simulation.step(self.simulation_speed)
            
            # Update UI
            self.ui_manager.update(time_delta)
            
            # Update statistics (throttle to every 5 frames for performance)
            if self.simulation.running and not self.showing_report:
                if self.simulation.time_step % 5 == 0:  # Update every 5 steps
                    self.update_statistics()
                # Refresh species selector less frequently (every 50 steps) to reduce overhead
                if self.simulation.time_step % 50 == 0:
                    self.update_species_selector()
            
            # Render - draw simulation first
            self.visualizer.update()
            
            # Clear dashboard area completely before drawing UI to prevent ghosting
            dashboard_rect = pygame.Rect(
                config.SIMULATION_WIDTH, 0,
                config.DASHBOARD_WIDTH, config.WINDOW_HEIGHT
            )
            # Fill with solid color to clear any previous content
            self.visualizer.screen.fill((50, 50, 50), dashboard_rect)
            
            # Now draw UI on top of cleared background
            self.ui_manager.draw_ui(self.visualizer.screen)
            
            # Draw color preview - update it every frame
            if ((self.current_species_index >= 0 and self.current_species_index < len(self.initial_species_list)) or
                (self.editing_mutated_species and self.current_species_id)):
                r = int(self.ui_elements['color_r_slider'].get_current_value())
                g = int(self.ui_elements['color_g_slider'].get_current_value())
                b = int(self.ui_elements['color_b_slider'].get_current_value())
                # Draw color preview on the panel's surface
                preview_panel = self.ui_elements['color_preview']
                if preview_panel.image is not None:
                    # Fill the panel's surface with the color
                    preview_panel.image.fill((r, g, b))
                    preview_panel.set_image(preview_panel.image)
            
            # Use flip() for full screen update to prevent ghosting
            pygame.display.flip()
        
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    app = SimulationApp()
    app.run()

