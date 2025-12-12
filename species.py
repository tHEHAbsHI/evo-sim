"""
Species configuration with selection coefficients.
"""

import random
import config


class Species:
    """Represents a species with selection coefficients that modify organism traits."""
    
    _next_id = 1
    
    def __init__(self, name=None, selection_coefficients=None):
        """
        Initialize a species.
        
        Args:
            name: Optional name for the species
            selection_coefficients: Dict of selection coefficients (defaults to all zeros)
        """
        self.id = Species._next_id
        Species._next_id += 1
        
        self.name = name or f"Species_{self.id}"
        
        # Color for visualization (RGB tuple, default None means auto-generate)
        self.color = None  # Will be set by visualizer or user
        
        # Mutation tracking
        self.mutation_index = 0  # 0 = original, 1+ = mutation generation
        self.parent_species_id = None  # ID of parent species if mutated
        
        # Initialize selection coefficients (additive modifiers)
        if selection_coefficients is None:
            self.selection_coefficients = {key: 0.0 for key in config.SELECTION_COEFFICIENTS.keys()}
        else:
            self.selection_coefficients = selection_coefficients.copy()
    
    def get_trait_value(self, base_value, trait_name):
        """
        Get the modified trait value based on selection coefficient.
        
        Args:
            base_value: Base value for the trait
            trait_name: Name of the trait (must match selection coefficient key)
        
        Returns:
            Modified value: base_value + selection_coefficient
        """
        coefficient = self.selection_coefficients.get(trait_name, 0.0)
        return base_value + coefficient
    
    def mutate(self, mutation_probability, mutation_variance, mutation_bias_strength=None):
        """
        Potentially mutate this species, creating a new species.
        
        Args:
            mutation_probability: Probability of mutation occurring
            mutation_variance: Variance for mutation distribution
            mutation_bias_strength: Strength of directional bias (None = use default from config)
        
        Returns:
            New Species object if mutation occurred, None otherwise
        """
        if random.random() > mutation_probability:
            return None
        
        # Use default bias strength if not provided
        if mutation_bias_strength is None:
            mutation_bias_strength = config.DEFAULT_MUTATION_BIAS_STRENGTH
        
        # Create new selection coefficients with mutations
        new_coefficients = {}
        for key, value in self.selection_coefficients.items():
            # Base mutation (normal distribution)
            base_mutation = random.gauss(0, mutation_variance)
            
            # Add directional bias: if current value is positive, bias toward positive mutations
            # If current value is negative, bias toward negative mutations
            # Bias strength scales with the magnitude of current value
            bias = value * mutation_bias_strength
            
            # Combine base mutation with bias
            mutation = base_mutation + bias
            
            new_coefficients[key] = value + mutation
        
        # Create new species with mutated coefficients
        mutation_name = f"{self.name}_mut{self.mutation_index + 1}"
        new_species = Species(name=mutation_name, selection_coefficients=new_coefficients)
        new_species.mutation_index = self.mutation_index + 1
        new_species.parent_species_id = self.id
        # Generate a new unique color for the mutated species based on its ID
        import colorsys
        hue = (new_species.id * 137.508) % 360  # Golden angle for good color distribution
        saturation = 0.7
        value = 0.9
        rgb = colorsys.hsv_to_rgb(hue / 360, saturation, value)
        new_species.color = tuple(int(c * 255) for c in rgb)
        return new_species
    
    def copy(self):
        """Create a copy of this species."""
        return Species(name=self.name, selection_coefficients=self.selection_coefficients.copy())

