"""
Default configuration constants for the evolutionary simulation.
"""

# Grid settings
DEFAULT_GRID_WIDTH = 50
DEFAULT_GRID_HEIGHT = 50
DEFAULT_WRAPAROUND = True

# Initial population settings
DEFAULT_INITIAL_POPULATION = 100
DEFAULT_INITIAL_EVOLVED_POPULATION = 0

# Energy settings
DEFAULT_MIN_ENERGY = 10.0
DEFAULT_MAX_ENERGY = 100.0
DEFAULT_BIRTH_ENERGY = 20.0
DEFAULT_MIN_REPRODUCTION_ENERGY = 30.0
DEFAULT_ENERGY_EXPENDITURE_MOVEMENT = 1.0

# Movement settings
DEFAULT_MOVEMENT_SPEED = 1.0
DEFAULT_MOVEMENT_ENERGY_COST = 1.0

# Power settings
DEFAULT_POWER = 1.0
DEFAULT_POWER_ENERGY_COST = 0.5

# Reproduction settings
DEFAULT_MIN_OFFSPRING = 1
DEFAULT_MAX_OFFSPRING = 3
DEFAULT_REPRODUCTION_CYCLE = 5  # Time steps between reproduction cycles

# Age settings
DEFAULT_MAX_AGE = 100

# Energy resource settings
DEFAULT_ENERGY_DENSITY = 0.1  # 0 to 1
DEFAULT_ENERGY_SPAWN_RATE = 0.01  # Probability per time step
DEFAULT_ENERGY_AMOUNT = 50.0  # Amount per energy deposit

# Evolution settings
DEFAULT_MUTATION_PROBABILITY = 0.01
DEFAULT_MUTATION_VARIANCE = 0.5  # Variance for mutation distribution (increased for larger changes)
DEFAULT_MUTATION_BIAS_STRENGTH = 0.3  # Strength of directional bias (0 = no bias, higher = stronger bias toward current direction)
DEFAULT_RANDOM_DEATH_PROBABILITY = 0.001
MAX_LIVING_MUTATIONS = 20  # Maximum number of living mutated species (prevents computation issues)

# Selection coefficient defaults (all start at 0 for default species)
SELECTION_COEFFICIENTS = {
    'max_age': 0.0,
    'power': 0.0,
    'speed': 0.0,
    'max_energy': 0.0,
    'min_reproduction_energy': 0.0,
    'movement_energy_cost': 0.0,
    'power_energy_cost': 0.0,
    'birth_energy': 0.0,
}

# Visualization settings
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 800
SIMULATION_WIDTH = 800
SIMULATION_HEIGHT = 800
DASHBOARD_WIDTH = 600

# Simulation speed
DEFAULT_SIMULATION_SPEED = 1  # Steps per frame

