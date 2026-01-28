import pygame
import random
import csv
import os
import time
import math
import joblib
import pandas as pd

# --- Constants & Configuration ---

# Dual Mode Settings
FAST_MODE = False  # Set to True for Data Generation (Uncapped FPS), False for Demo (60 FPS)

# Physics & Time
DT = 0.016  # Fixed simulation time step (approx 60 FPS physics)
PHYSICS_STEPS_PER_FRAME = 100 if FAST_MODE else 1

# Window & Visuals
WIDTH, HEIGHT = 800, 800
FPS = 60
BG_COLOR = (30, 30, 30)  # Dark Gray
ROAD_COLOR = (50, 50, 50)
MARKING_COLOR = (200, 200, 200)

# Lane Geometry (Simplified 4-way intersection)
# Lane Geometry (Resized for Large Vehicles)
LANE_WIDTH = 120 # Increased from 50
ROAD_WIDTH = LANE_WIDTH * 2 
CENTER_X, CENTER_Y = WIDTH // 2, HEIGHT // 2

# Traffic Light Timings
GREEN_DURATION = 5.0
YELLOW_DURATION = 2.0
ALL_RED_DURATION = 1.0

# Vehicle Types & PCU
VEHICLE_TYPES = {
    'car': {'pcu': 1.0, 'color': (0, 0, 255), 'size': (50, 100), 'speed': 200},      # Blue, Medium (50x100)
    'bike': {'pcu': 0.5, 'color': (0, 255, 255), 'size': (20, 50), 'speed': 220},    # Cyan (Motorcycle), Small (20x50)
    'bus': {'pcu': 3.0, 'color': (255, 255, 0), 'size': (60, 200), 'speed': 150},    # Yellow, Long (60x200)
    'truck': {'pcu': 3.5, 'color': (255, 0, 0), 'size': (70, 200), 'speed': 140},    # Red, Large (70x200)
    'rickshaw': {'pcu': 0.8, 'color': (255, 215, 0), 'size': (25, 15), 'speed': 200}  # Yellow/Black, Small (25x15), matches car speed
}
VEHICLE_PROBS = ['car'] * 60 + ['bike'] * 20 + ['bus'] * 10 + ['truck'] * 10 + ['rickshaw'] * 15

# Directions
NORTH = 0
SOUTH = 1
EAST = 2
WEST = 3
DIRS_STR = {NORTH: "North", SOUTH: "South", EAST: "East", WEST: "West"}

# Physics - Safety
SAFE_MARGIN = 40  # Minimum gap (pixels) between vehicles - increased for visibility

CSV_FILENAME = "traffic_data_normal.csv"
DATA_SAVE_INTERVAL = 15.0 # seconds

# --- Hardware Hooks ---


# --- Asset Management ---
# (Removed external asset loading as per requirement for procedural generation)

# --- Classes ---

class Vehicle:
    def __init__(self, direction, vehicle_type, assets=None):
        self.direction = direction
        self.type_name = vehicle_type
        self.type_data = VEHICLE_TYPES[vehicle_type]
        self.pcu = self.type_data['pcu']
        
        # Handle dynamic speed for rickshaw
        speed_config = self.type_data['speed']
        if isinstance(speed_config, tuple):  # Speed range for rickshaw
            self.speed = random.randint(speed_config[0], speed_config[1])
        else:
            self.speed = speed_config
            
        self.color = self.type_data['color']
        
        # Define Dimensions: (Width, Length) from constants
        # Width = Across lane, Length = Along movement
        base_wid = self.type_data['size'][0]
        base_len = self.type_data['size'][1]

        self.image = None
        
        # --- Directional Sprite Usage (No Rotation) ---
        # Select the correct pre-oriented image based on lane direction
        if assets and isinstance(assets, dict):
            # Determine which directional folder to use based on lane
            direction_key = None
            if direction == NORTH:
                # North lane (moving south/down on screen) uses 'up' folder
                direction_key = 'up'
            elif direction == SOUTH:
                # South lane (moving north/up on screen) uses 'down' folder
                direction_key = 'down'
            elif direction == EAST:
                # East lane (moving east/right on screen) uses 'right' folder
                direction_key = 'right'
            elif direction == WEST:
                # West lane (moving west/left on screen) uses 'left' folder
                direction_key = 'left'
            
            # Load the pre-oriented image
            if direction_key and direction_key in assets and vehicle_type in assets[direction_key]:
                self.image = assets[direction_key][vehicle_type]
                self.width, self.length = self.image.get_size()
                self.rect = self.image.get_rect()
                # DONE: Using directional sprite, skip procedural generation
            
        if not self.image:
            # Fallback: Procedural Visual Generation
            if direction in [NORTH, SOUTH]:
                self.width = base_wid
                self.length = base_len
            else:
                self.width = base_len # Rotated
                self.length = base_wid # Rotated
            
            self.rect = pygame.Rect(0, 0, self.width, self.length)
            
            self.image = pygame.Surface((self.width, self.length), pygame.SRCALPHA)
            
            # 1. Main Body
            pygame.draw.rect(self.image, self.color, (0, 0, self.width, self.length), border_radius=3)
            
            # 2. Cabin (Gray window area) - 20% margin
            cabin_margin = 3
            if self.width > 6 and self.length > 6:
                cabin_rect = (cabin_margin, cabin_margin, self.width - 2*cabin_margin, self.length - 2*cabin_margin)
                pygame.draw.rect(self.image, (50, 50, 50), cabin_rect, border_radius=2)
                
            # 3. Headlights (Yellow) - Dependent on direction
            hl_color = (255, 255, 0)
            hl_size = 3
            
            # Helper to draw light at x, y
            def draw_light(x, y):
                pygame.draw.rect(self.image, hl_color, (x, y, hl_size, hl_size))

            if direction == NORTH: 
                # Top edge
                draw_light(2, 0)
                draw_light(self.width - 2 - hl_size, 0)
            elif direction == SOUTH:
                # Bottom edge
                draw_light(2, self.length - hl_size)
                draw_light(self.width - 2 - hl_size, self.length - hl_size)
            elif direction == EAST:
                # Right edge
                draw_light(self.width - hl_size, 2)
                draw_light(self.width - hl_size, self.length - 2 - hl_size)
            elif direction == WEST:
                # Left edge
                draw_light(0, 2)
                draw_light(0, self.length - 2 - hl_size)

        self.stopped = False
        
        # Spawn points & Velocities
        offset = LANE_WIDTH // 2
        
        if direction == NORTH: # Moving North (Up)
            self.x = CENTER_X + offset
            self.y = HEIGHT + 50
            self.vx, self.vy = 0, -self.speed
        elif direction == SOUTH: # Moving South (Down)
            self.x = CENTER_X - offset
            self.y = -50
            self.vx, self.vy = 0, self.speed
        elif direction == EAST: # Moving East (Right)
            self.x = -50
            self.y = CENTER_Y + offset
            self.vx, self.vy = self.speed, 0
        elif direction == WEST: # Moving West (Left)
            self.x = WIDTH + 50
            self.y = CENTER_Y - offset
            self.vx, self.vy = -self.speed, 0
            
        self.rect.center = (int(self.x), int(self.y))
            
    def update(self, dt, should_stop):
        if should_stop:
            self.stopped = True
            # DO NOT UPDATE POSITION - vehicle must remain stationary
        else:
            self.stopped = False
            self.x += self.vx * dt
            self.y += self.vy * dt
            
        self.rect.center = (int(self.x), int(self.y))
        
    def draw(self, surface):
        surface.blit(self.image, self.rect)
    
    def is_off_screen(self):
        return (self.x < -300 or self.x > WIDTH + 300 or 
                self.y < -300 or self.y > HEIGHT + 300)



class TrafficSimulation:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("TrafCon 360 - Traffic Data Generator")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 20)
        self.large_font = pygame.font.SysFont("Arial", 30, bold=True)
        
        # Compact fonts for dashboard
        self.header_font = pygame.font.SysFont("Arial", 18, bold=True)
        self.sub_header_font = pygame.font.SysFont("Arial", 14)
        self.text_font = pygame.font.SysFont("Consolas", 12)
        
        # Load Assets
        # Load Assets
        self.assets = self.load_assets()
        
        # AI Model Loading
        self.ai_model = None
        self.ai_mode = False
        self.current_prediction = "N/A"
        try:
            self.ai_model = joblib.load('traffic_model.pkl')
            self.ai_mode = True
            print("✓ AI Model loaded successfully - AI MODE ACTIVE")
        except FileNotFoundError:
            print("⚠ Warning: traffic_model.pkl not found. Running in MANUAL mode.")
            print("  Run train_ai.py first to generate the model.")
        except Exception as e:
            print(f"⚠ Error loading AI model: {e}. Running in MANUAL mode.")
        
        # State
        self.sim_time = 0.0 # Seconds
        self.hour_of_day = 0.0
        self.running = True
        self.time_scale = 1.0 # Added for Turbo Mode
        self.is_recording = True # Default to recording since we save data
        self.vehicles = []
        
        # Traffic Lights (Simple NS / EW toggle)
        self.light_state = 0
        self.light_timer = 0.0
        
        # Data Collection
        self.last_save_time = 0.0
        
        if not os.path.exists(CSV_FILENAME):
            with open(CSV_FILENAME, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["Sim_Time", "Hour_of_Day", "North_PCU", "South_PCU", "East_PCU", "West_PCU", "Traffic_Label"])

    def load_assets(self):
        """Load direction-specific sprites from up, down, left, right folders"""
        assets = {'up': {}, 'down': {}, 'left': {}, 'right': {}}
        
        try:
            # Define scaling dimensions based on orientation
            # For Left/Right (horizontal): Width x Height
            # For Up/Down (vertical): Swap dimensions (Height x Width becomes Width x Height)
            
            scaling = {
                'left': {
                    'car': (35, 22),
                    'bike': (20, 12),
                    'bus': (55, 24),
                    'truck': (60, 26),
                    'rickshaw': (25, 18)
                },
                'right': {
                    'car': (35, 22),
                    'bike': (20, 12),
                    'bus': (55, 24),
                    'truck': (60, 26),
                    'rickshaw': (25, 18)
                },
                'up': {
                    'car': (22, 35),
                    'bike': (12, 20),
                    'bus': (24, 55),
                    'truck': (26, 60),
                    'rickshaw': (18, 25)
                },
                'down': {
                    'car': (22, 35),
                    'bike': (12, 20),
                    'bus': (24, 55),
                    'truck': (26, 60),
                    'rickshaw': (18, 25)
                }
            }
            
            # Loop through each direction folder
            for direction in ['up', 'down', 'left', 'right']:
                folder_path = os.path.join("assets", direction)
                
                if not os.path.exists(folder_path):
                    print(f"Warning: Folder '{folder_path}' not found.")
                    continue
                
                # Load each vehicle type
                for vehicle_type in ['car', 'bike', 'bus', 'truck', 'rickshaw']:
                    filename = f"{vehicle_type}.png"
                    file_path = os.path.join(folder_path, filename)
                    
                    if os.path.exists(file_path):
                        # Load image
                        img = pygame.image.load(file_path).convert()
                        
                        # Set transparency
                        colorkey = img.get_at((0, 0))
                        img.set_colorkey(colorkey)
                        
                        # Scale according to orientation
                        target_size = scaling[direction][vehicle_type]
                        assets[direction][vehicle_type] = pygame.transform.scale(img, target_size)
                        
                        print(f"Loaded {direction}/{vehicle_type}.png | Size: {target_size[0]}x{target_size[1]}")
                    else:
                        print(f"Warning: {file_path} not found.")
            
            return assets
            
        except Exception as e:
            print(f"Error loading assets: {e}")
            return {'up': {}, 'down': {}, 'left': {}, 'right': {}}

    def send_to_esp32(self, north_green: bool, east_green: bool):
        pass

    def get_schedule_spawn_chance(self):
        day_seconds = self.sim_time % 86400
        hour = day_seconds / 3600.0
        
        # Schedule Configuration: (StartHour, EndHour, StartRate, EndRate, Label)
        # We process segments. If in a gap, we interpolate.
        
        # Defined Periods from user request:
        # 00:00-05:00: Very Low (1%)
        # 07:00-09:00: Peak AM (7%)
        # 10:00-15:00: Medium (4%)
        # 16:00-18:30: Peak PM (9% - Highest)
        
        rate = 0.01
        label = "Night"
        
        if 0 <= hour < 5:
            rate, label = 0.01, "Very Low (Night)"
        elif 5 <= hour < 7:
            # Transition 1% -> 7%
            progress = (hour - 5) / 2.0
            rate = 0.01 + (0.07 - 0.01) * progress
            label = "Transition (AM Rise)"
        elif 7 <= hour < 9:
            rate, label = 0.07, "Peak AM"
        elif 9 <= hour < 10:
            # Transition 7% -> 4%
            progress = (hour - 9) / 1.0
            rate = 0.07 + (0.04 - 0.07) * progress
            label = "Transition (Morning Calming)"
        elif 10 <= hour < 15:
            rate, label = 0.04, "Medium (Midday)"
        elif 15 <= hour < 16:
            # Transition 4% -> 9%
            progress = (hour - 15) / 1.0
            rate = 0.04 + (0.09 - 0.04) * progress
            label = "Transition (Pre-Peak PM)"
        elif 16 <= hour < 18.5:
            rate, label = 0.09, "Peak PM"
        elif 18.5 <= hour < 20:
            # Transition 9% -> 2%
            progress = (hour - 18.5) / 1.5
            rate = 0.09 + (0.02 - 0.09) * progress
            label = "Transition (Evening Taper)"
        else: 
            # 20:00 to 24:00 -> Tapering 2%
            rate, label = 0.02, "Tapering"
            
        return rate, label

    def spawn_vehicles(self):
        chance, _ = self.get_schedule_spawn_chance()
        # Scale spawn probability with time_scale so turbo mode spawns more vehicles
        spawn_prob = chance * (DT * self.time_scale * 60) 
        
        if random.random() < spawn_prob:
            lane = random.choice([NORTH, SOUTH, EAST, WEST])
            v_type = random.choice(VEHICLE_PROBS)
            
            # Simple overlap check (don't spawn if too close to last spawn in this lane)
            clear = True
            for v in self.vehicles:
                if v.direction == lane:
                     dist = ((v.x - (CENTER_X if lane in [NORTH, SOUTH] else (WIDTH+50 if lane==WEST else -50)))**2 + 
                             (v.y - (HEIGHT+50 if lane==NORTH else (-50 if lane==SOUTH else CENTER_Y)))**2)**0.5
                     if dist < 250: # Increased Safe distance for larger vehicles
                         clear = False
                         break
            
            if clear:
                # 2. Physics Check: Ensure Spawn Point is NOT occupied
                # Create a temporary rect for collision check
                # We need dimensions. 
                # Use default dims for type.
                # However, Vehicle init creates the rect. 
                # Let's create a temp Vehicle? Expensive? 
                # Better: Math check.
                
                # Actually, "stacking at the edge" implies overlap.
                # Let's iterate vehicles and check simple distance to spawn point < (TheirLen/2 + MyLen/2 + Buffer)
                
                # Get dimensions
                spawn_w, spawn_l = VEHICLE_TYPES[v_type]['size'] # (W, L) -> Length is movement axis
                
                # My Center?
                offset = LANE_WIDTH // 2
                sx, sy = 0, 0
                if lane == NORTH: sx, sy = CENTER_X + offset, HEIGHT + 50
                elif lane == SOUTH: sx, sy = CENTER_X - offset, -50
                elif lane == EAST: sx, sy = -50, CENTER_Y + offset
                elif lane == WEST: sx, sy = WIDTH + 50, CENTER_Y - offset
                
                spawn_occupied = False
                for v in self.vehicles:
                    # Only check relevant vehicles (same lane or very close)
                    # Simple 2D distance check is easiest.
                    dist = ((v.x - sx)**2 + (v.y - sy)**2)**0.5
                    # Heuristic: If closer than max possible combined length (e.g. 300)
                    if dist < 250:
                        spawn_occupied = True
                        break
                
                if not spawn_occupied:
                    self.vehicles.append(Vehicle(lane, v_type, self.assets))

    def get_ai_prediction(self):
        """Get AI prediction based on current traffic conditions"""
        if not self.ai_mode or self.ai_model is None:
            return "Manual Mode"
        
        try:
            # Calculate current PCU values for each direction
            n_pcu, _ = self.update_pcu_stats(NORTH)
            s_pcu, _ = self.update_pcu_stats(SOUTH)
            e_pcu, _ = self.update_pcu_stats(EAST)
            w_pcu, _ = self.update_pcu_stats(WEST)
            
            # Get current hour
            hour = (self.sim_time % 86400) / 3600.0
            
            # Create DataFrame matching training columns
            input_data = pd.DataFrame({
                'Hour_of_Day': [hour],
                'North_PCU': [n_pcu],
                'South_PCU': [s_pcu],
                'East_PCU': [e_pcu],
                'West_PCU': [w_pcu]
            })
            
            # Get prediction
            prediction = self.ai_model.predict(input_data)[0]
            return prediction
            
        except Exception as e:
            print(f"AI Prediction Error: {e}")
            return "Error"

    def update_lights(self):
        # Get AI prediction and set green duration based on traffic level
        if self.ai_mode:
            self.current_prediction = self.get_ai_prediction()
            
            # Map prediction to green light duration
            if "Very Low" in self.current_prediction or "Night" in self.current_prediction:
                green_duration = 5.0
            elif "Low" in self.current_prediction or "Morning" in self.current_prediction:
                green_duration = 10.0
            elif "Medium" in self.current_prediction or "Office" in self.current_prediction or "Midday" in self.current_prediction:
                green_duration = 15.0
            elif "High" in self.current_prediction or "Festival" in self.current_prediction or "Peak" in self.current_prediction:
                green_duration = 20.0
            else:
                green_duration = GREEN_DURATION  # Default fallback
        else:
            green_duration = GREEN_DURATION
            self.current_prediction = "Manual Mode"
        
        self.light_timer += DT
        if self.light_state == 0: # NS Green
            if self.light_timer > green_duration: self.light_state, self.light_timer = 1, 0
        elif self.light_state == 1: # NS Yellow
            if self.light_timer > YELLOW_DURATION: self.light_state, self.light_timer = 2, 0
        elif self.light_state == 2: # All Red
            if self.light_timer > ALL_RED_DURATION: self.light_state, self.light_timer = 3, 0
        elif self.light_state == 3: # EW Green
            if self.light_timer > green_duration: self.light_state, self.light_timer = 4, 0
        elif self.light_state == 4: # EW Yellow
            if self.light_timer > YELLOW_DURATION: self.light_state, self.light_timer = 5, 0
        elif self.light_state == 5: # All Red
            if self.light_timer > ALL_RED_DURATION: self.light_state, self.light_timer = 0, 0

    def get_light_colors(self):
        ns, ew = (255, 0, 0), (255, 0, 0)
        if self.light_state == 0: ns = (0, 255, 0)
        elif self.light_state == 1: ns = (255, 255, 0)
        if self.light_state == 3: ew = (0, 255, 0)
        elif self.light_state == 4: ew = (255, 255, 0)
        return ns, ew

    def step(self):
        # Input Handling for Simulation Controls
        keys = pygame.key.get_pressed()
        
        # Turbo Mode (Space Toggle) - Simple check (better with event loop but polling works if brief)
        # Note: Ideally this should be in event loop to avoid rapid toggling, but we'll use a simple latch or just polling + delay?
        # Standard approach for 'toggle' in step is tricky. Let's move input to run() actually?
        # Or, just check events in run() and set flags.
        # But 'step' handles logic. Let's do it here but we need one-shot.
        # Since we are refactoring, let's just check keys here for Sim Time Jumps which are continuous/instant resets.
        # For toggle, we need to defer to event loop or handle keyup. 
        # Actually, user asked to check in handle_input (implied separate or part of loop).
        # Let's add a handle_input method call in run() loop instead of mixing here?
        # User said: "In handle_input, check for..." - I don't have handle_input. I will put it in `run` loop events or create `handle_input`.
        
        # Let's modify this method to just use the physics step logic, and move input reading to `run` or a new method called from `run`.
        # However, to be minimally invasive, I will put the *application* of time scale here.
        
        dt_scaled = DT * self.time_scale
        self.sim_time += dt_scaled
        self.hour_of_day = self.sim_time / 3600.0
        self.update_lights()
        self.spawn_vehicles()
        
        ns_color, ew_color = self.get_light_colors()
        # Light Logic
        # Light States: 0=NS Green, 1=NS Yellow, 2=All Red, 3=EW Green, 4=EW Yellow, 5=All Red
        
        # Determine strict STOP signal: Red or Yellow? 
        # Drivers typically stop on Yellow if safe. Simplify: Stop on NOT Green.
        ns_go = (self.light_state == 0)
        ew_go = (self.light_state == 3)
        
        # Update Vehicles
        for v in self.vehicles:
            should_stop = False
            
            # 1. Intersection Logic with Buffer Distance
            intersection_limit = LANE_WIDTH + 10
            stop_buffer = 15  # Buffer distance to stop BEFORE the line
            stop_line = 0
            is_green = False
            should_check_light = False
            
            # Determine Context and use rect edges for accurate stopping
            if v.direction in [NORTH, SOUTH]:
                is_green = ns_go
                if v.direction == NORTH: 
                    # Moving UP (decreasing Y). Stop line is below center.
                    stop_line = CENTER_Y + intersection_limit
                    # Check if vehicle front (top edge) is approaching the stop line
                    if v.rect.top <= stop_line + stop_buffer and v.rect.top > stop_line - 50:
                        should_check_light = True
                        
                else: # SOUTH
                    # Moving DOWN (increasing Y). Stop line is above center.
                    stop_line = CENTER_Y - intersection_limit
                    # Check if vehicle front (bottom edge) is approaching the stop line
                    if v.rect.bottom >= stop_line - stop_buffer and v.rect.bottom < stop_line + 50:
                        should_check_light = True
            else:
                is_green = ew_go
                if v.direction == EAST:
                    # Moving RIGHT (increasing X). Stop line is left of center.
                    stop_line = CENTER_X - intersection_limit
                    # Check if vehicle front (right edge) is approaching the stop line
                    if v.rect.right >= stop_line - stop_buffer and v.rect.right < stop_line + 50:
                        should_check_light = True
                        
                else: # WEST
                    # Moving LEFT (decreasing X). Stop line is right of center.
                    stop_line = CENTER_X + intersection_limit
                    # Check if vehicle front (left edge) is approaching the stop line
                    if v.rect.left <= stop_line + stop_buffer and v.rect.left > stop_line - 50:
                        should_check_light = True
            
            # Check Light - Stop if red/yellow and we're in the stopping zone
            if not is_green and should_check_light:
                should_stop = True

            # 2. Car Following Logic (Brake for lead vehicle)
            # Find lead vehicle and enforce strict safety buffer
            lead_dist = 9999
            
            for other in self.vehicles:
                if other is v: continue
                if other.direction != v.direction: continue
                
                # Calculate bumper-to-bumper distance
                # d_other = center-to-center distance (positive if 'other' is ahead)
                d_other = 0
                if v.direction == NORTH: d_other = v.y - other.y # Positive if other has smaller Y (Higher/Up)
                elif v.direction == SOUTH: d_other = other.y - v.y # Positive if other has larger Y (Lower/Down)
                elif v.direction == EAST: d_other = other.x - v.x # Positive if other has larger X (Right)
                elif v.direction == WEST: d_other = v.x - other.x # Positive if other has smaller X (Left)
                
                # Gap = (Center Distance) - (My Front to Center) - (Other Center to Rear)
                # This gives us the actual bumper-to-bumper gap
                gap = d_other - (v.length / 2) - (other.length / 2)
                
                if gap > 0 and gap < lead_dist:
                    lead_dist = gap
            
            # Enforce SAFE_MARGIN: Stop if gap is less than required buffer
            if lead_dist < SAFE_MARGIN:
                should_stop = True
                
            # Execute
            v.update(dt_scaled, should_stop)

        self.vehicles = [v for v in self.vehicles if not v.is_off_screen()]
        
        if self.sim_time - self.last_save_time >= DATA_SAVE_INTERVAL:
            self.save_data()
            self.last_save_time = self.sim_time

            self.send_to_esp32(ns_go, ew_go)
        
        # Auto-Quit Feature: Final cycle check
        if self.hour_of_day >= 24.0:
            print("✓ 24-Hour Cycle Complete. Auto-saving and closing...")
            self.running = False

    def update_pcu_stats(self, lane_direction):
        """Calculate PCU for a specific lane using explicit count-multiply formula"""
        # Define Standard PCU Weights
        pcu_weights = {
            'car': 1.0,
            'truck': 3.0,
            'bus': 2.5,
            'rickshaw': 1.0,
            'bike': 0.5
        }
        
        # Get all vehicles in this lane
        lane_vehicles = [v for v in self.vehicles if v.direction == lane_direction]
        
        # Count each type
        type_counts = {
            'car': len([v for v in lane_vehicles if v.type_name == 'car']),
            'truck': len([v for v in lane_vehicles if v.type_name == 'truck']),
            'bus': len([v for v in lane_vehicles if v.type_name == 'bus']),
            'rickshaw': len([v for v in lane_vehicles if v.type_name == 'rickshaw']),
            'bike': len([v for v in lane_vehicles if v.type_name == 'bike'])
        }
        
        # Apply the formula: (num_type * pcu_weight) for each type
        pcu_values = {}
        total_pcu = 0.0
        
        for v_type, count in type_counts.items():
            pcu = count * pcu_weights[v_type]
            pcu_values[v_type] = pcu
            total_pcu += pcu
        
        # Build breakdown string for display
        breakdown_parts = []
        for v_type in ['truck', 'bus', 'car', 'rickshaw', 'bike']:  # Order by importance
            count = type_counts[v_type]
            pcu = pcu_values[v_type]
            if count > 0:
                breakdown_parts.append(f"{count} {v_type.capitalize()}({pcu:.1f})")
        
        breakdown_str = " + ".join(breakdown_parts) if breakdown_parts else "0"
        
        return total_pcu, breakdown_str
    
    def save_data(self):
        # Forced update: Get live density directly from current screen state
        n_pcu, _ = self.update_pcu_stats(NORTH)
        s_pcu, _ = self.update_pcu_stats(SOUTH)
        e_pcu, _ = self.update_pcu_stats(EAST)
        w_pcu, _ = self.update_pcu_stats(WEST)

        _, label = self.get_schedule_spawn_chance()
        hour = (self.sim_time % 86400) / 3600.0
        row = [f"{self.sim_time:.2f}", f"{hour:.2f}", 
               n_pcu, s_pcu, e_pcu, w_pcu, label]
        
        with open(CSV_FILENAME, 'a', newline='') as f:
            csv.writer(f).writerow(row)
        print(f"Data Saved @ T={self.sim_time:.1f}s | {label} | Live PCU: N={n_pcu}, S={s_pcu}, E={e_pcu}, W={w_pcu}")

    def draw(self):
        self.screen.fill(BG_COLOR)
        # Roads
        pygame.draw.rect(self.screen, ROAD_COLOR, (CENTER_X - LANE_WIDTH, 0, LANE_WIDTH*2, HEIGHT))
        pygame.draw.rect(self.screen, ROAD_COLOR, (0, CENTER_Y - LANE_WIDTH, WIDTH, LANE_WIDTH*2))
        
        # --- Yellow Center Dividers (Indian Road Look) ---
        yellow_color = (255, 255, 0)
        divider_width = 3
        
        # Vertical yellow divider (separates North/South lanes)
        pygame.draw.line(self.screen, yellow_color, (CENTER_X, 0), (CENTER_X, HEIGHT), divider_width)
        
        # Horizontal yellow divider (separates East/West lanes)
        pygame.draw.line(self.screen, yellow_color, (0, CENTER_Y), (WIDTH, CENTER_Y), divider_width)

        
        # --- Permanent Stop Lines (White) ---
        # Draw thick white lines at each stopping point
        stop_line_color = (255, 255, 255)
        stop_line_width = 4
        intersection_limit = LANE_WIDTH + 10
        
        # North Lane (horizontal line above intersection)
        north_stop_y = CENTER_Y + intersection_limit
        pygame.draw.line(self.screen, stop_line_color, 
                        (CENTER_X, north_stop_y), 
                        (CENTER_X + LANE_WIDTH, north_stop_y), 
                        stop_line_width)
        
        # South Lane (horizontal line below intersection)
        south_stop_y = CENTER_Y - intersection_limit
        pygame.draw.line(self.screen, stop_line_color, 
                        (CENTER_X - LANE_WIDTH, south_stop_y), 
                        (CENTER_X, south_stop_y), 
                        stop_line_width)
        
        # East Lane (vertical line right of intersection)
        east_stop_x = CENTER_X - intersection_limit
        pygame.draw.line(self.screen, stop_line_color, 
                        (east_stop_x, CENTER_Y), 
                        (east_stop_x, CENTER_Y + LANE_WIDTH), 
                        stop_line_width)
        
        # West Lane (vertical line left of intersection)
        west_stop_x = CENTER_X + intersection_limit
        pygame.draw.line(self.screen, stop_line_color, 
                        (west_stop_x, CENTER_Y - LANE_WIDTH), 
                        (west_stop_x, CENTER_Y), 
                        stop_line_width)

        
        # --- Holographic Path Arrows (Virtual Road Markings) ---
        # Drawn BEFORE vehicles so they drive over them
        
        def draw_arrow(x, y, angle):
            # Create a surface for the arrow with alpha
            size = 80
            arrow_surf = pygame.Surface((size, size), pygame.SRCALPHA)
            
            # Green color with alpha
            color = (0, 255, 0, 100) # Semi-transparent Green
            
            # Points for a simple arrow pointing RIGHT (0 degrees)
            # Then we rotate it.
            # Shape: Triangle head + Rectangle body
            # Body: (0, 30, 50, 20)
            # Head: (50, 10, 80, 40) -> (50, 10), (80, 40), (50, 70)
            
            pygame.draw.rect(arrow_surf, color, (0, 30, 50, 20))
            pygame.draw.polygon(arrow_surf, color, [(50, 10), (80, 40), (50, 70)])
            
            # Rotate
            rotated = pygame.transform.rotate(arrow_surf, angle)
            rect = rotated.get_rect(center=(x, y))
            self.screen.blit(rotated, rect)

        ns_col, ew_col = self.get_light_colors()
        ns_green = (self.light_state == 0) # Green only, not yellow
        ew_green = (self.light_state == 3)
        
        offset = LANE_WIDTH // 2
        
        # Draw Arrows if Green
        if ns_green:
            # North Lane (My South Direction, Moving DOWN): Arrow DOWN (-90)
            # Position: Center X - Offset, Top side (but drawn centrally or near stop line?)
            # User said "Draw a large Green Arrow... in the North Lane".
            # Let's place it just before the intersection to show "Go".
            draw_arrow(CENTER_X - offset, CENTER_Y - 100, -90)
            
            # South Lane (My North Direction, Moving UP): Arrow UP (90)
            draw_arrow(CENTER_X + offset, CENTER_Y + 100, 90)
            
        if ew_green:
            # East Lane (My West Direction, Moving LEFT): Arrow LEFT (180)
            draw_arrow(CENTER_X + 100, CENTER_Y - offset, 180)
            
            # West Lane (My East Direction, Moving RIGHT): Arrow RIGHT (0)
            draw_arrow(CENTER_X - 100, CENTER_Y + offset, 0)

        for v in self.vehicles: v.draw(self.screen)
        
        # Draw Player - REMOVED
            
        # --- Simple Traffic Lights (Floating) ---
        # Reverted to simple positioning
        # North Light (Top-Left)
        pygame.draw.rect(self.screen, ns_col, (CENTER_X - LANE_WIDTH - 20, CENTER_Y - 100, 20, 40))
        # South Light (Bottom-Right)
        pygame.draw.rect(self.screen, ns_col, (CENTER_X + LANE_WIDTH, CENTER_Y + 60, 20, 40))
        # East Light (Top-Right)
        pygame.draw.rect(self.screen, ew_col, (CENTER_X + 60, CENTER_Y - LANE_WIDTH - 20, 40, 20)) 
        # West Light (Bottom-Left)
        pygame.draw.rect(self.screen, ew_col, (CENTER_X - 100, CENTER_Y + LANE_WIDTH, 40, 20))

        # Helper function for text wrapping
        def wrap_text(text, max_chars):
            """Splits text into multiple lines if it exceeds max_chars"""
            if len(text) <= max_chars:
                return [text]
            
            lines = []
            words = text.split(' ')
            current_line = ""
            
            for word in words:
                if len(current_line + word) <= max_chars:
                    current_line += word + " "
                else:
                    if current_line:
                        lines.append(current_line.strip())
                    current_line = word + " "
            
            if current_line:
                lines.append(current_line.strip())
            
            return lines
        
        # --- QUADRANT-BASED DASHBOARD LAYOUT ---
        margin = 15
        box_width = 280
        
        # Get time and traffic data
        hours = int((self.sim_time % 86400) // 3600)
        mins = int(((self.sim_time % 86400) % 3600) // 60)
        secs = int((self.sim_time % 86400) % 60)
        _, label = self.get_schedule_spawn_chance()
        
        # Calculate PCU stats for all lanes
        n_count = len([v for v in self.vehicles if v.direction == NORTH])
        s_count = len([v for v in self.vehicles if v.direction == SOUTH])
        e_count = len([v for v in self.vehicles if v.direction == EAST])
        w_count = len([v for v in self.vehicles if v.direction == WEST])
        
        n_pcu, n_breakdown = self.update_pcu_stats(NORTH)
        s_pcu, s_breakdown = self.update_pcu_stats(SOUTH)
        e_pcu, e_breakdown = self.update_pcu_stats(EAST)
        w_pcu, w_breakdown = self.update_pcu_stats(WEST)
        
        # Define attributes for external access/dashboard
        self.north_pcu, self.south_pcu, self.east_pcu, self.west_pcu = n_pcu, s_pcu, e_pcu, w_pcu
        
        densities = {
            'North': n_count, 'South': s_count,
            'East': e_count, 'West': w_count
        }
        
        pcu_values = {
            'North': (n_pcu, n_breakdown),
            'South': (s_pcu, s_breakdown),
            'East': (e_pcu, e_breakdown),
            'West': (w_pcu, w_breakdown)
        }
        
        max_lane = max(pcu_values, key=lambda x: pcu_values[x][0])
        max_pcu = pcu_values[max_lane][0]
        max_breakdown = pcu_values[max_lane][1]
        
        # ===== TOP-LEFT: TIME & STATUS =====
        tl_x, tl_y = margin, margin
        tl_box = pygame.Surface((box_width, 140), pygame.SRCALPHA)  # Increased height for AI info
        tl_box.fill((0, 0, 0, 200))
        self.screen.blit(tl_box, (tl_x, tl_y))
        
        y_pos = tl_y + 8
        x_pos = tl_x + 12
        
        # Time (16pt, bold)
        time_surf = self.header_font.render(f"Time: {hours:02}:{mins:02}:{secs:02}", True, (255, 255, 255))
        self.screen.blit(time_surf, (x_pos, y_pos))
        y_pos += 20
        
        # Traffic Status
        traffic_surf = self.sub_header_font.render(f"Traffic: {label}", True, (180, 180, 180))
        self.screen.blit(traffic_surf, (x_pos, y_pos))
        y_pos += 18
        
        # AI MODE Display
        if self.ai_mode:
            ai_mode_text = "AI MODE: ACTIVE"
            ai_mode_color = (0, 255, 0)  # Green
        else:
            ai_mode_text = "AI MODE: MANUAL"
            ai_mode_color = (255, 100, 100)  # Red
        
        ai_mode_surf = self.sub_header_font.render(ai_mode_text, True, ai_mode_color)
        self.screen.blit(ai_mode_surf, (x_pos, y_pos))
        y_pos += 18
        
        # AI Prediction Display
        if self.ai_mode:
            # Truncate prediction if too long
            pred_display = self.current_prediction
            if len(pred_display) > 20:
                pred_display = pred_display[:17] + "..."
            pred_surf = self.sub_header_font.render(f"Prediction: {pred_display}", True, (100, 200, 255))
            self.screen.blit(pred_surf, (x_pos, y_pos))
            y_pos += 18
        
        # Speed Mode
        if self.time_scale > 1.0:
            speed_text = f"Speed: {int(self.time_scale)}x TURBO"
            speed_color = (255, 100, 100)
        else:
            speed_text = "Speed: 1x REAL-TIME"
            speed_color = (100, 255, 100)
        speed_surf = self.sub_header_font.render(speed_text, True, speed_color)
        self.screen.blit(speed_surf, (x_pos, y_pos))
        
        # ===== TOP-RIGHT: TRAFFIC STATS & PCU =====
        tr_x = WIDTH - box_width - margin
        tr_y = margin
        tr_box = pygame.Surface((box_width, 240), pygame.SRCALPHA)
        tr_box.fill((0, 0, 0, 200))
        self.screen.blit(tr_box, (tr_x, tr_y))
        
        y_pos = tr_y + 8
        x_pos = tr_x + 12
        
        # Title
        title_surf = self.header_font.render("TRAFFIC STATS", True, (255, 255, 255))
        self.screen.blit(title_surf, (x_pos, y_pos))
        y_pos += 20
        
        # Separator
        pygame.draw.line(self.screen, (80, 80, 80),
                        (tr_x + 8, y_pos), (tr_x + box_width - 8, y_pos), 1)
        y_pos += 8
        
        # Priority section
        if max_pcu > 0:
            # Priority lane
            prio_surf = self.sub_header_font.render(f"Priority Lane: {max_lane.upper()}", True, (255, 255, 100))
            self.screen.blit(prio_surf, (x_pos, y_pos))
            y_pos += 18
            
            # Math label
            math_label = self.text_font.render("Math:", True, (180, 180, 180))
            self.screen.blit(math_label, (x_pos, y_pos))
            y_pos += 14
            
            # Calculation (wrapped)
            wrapped = wrap_text(max_breakdown, 32)
            for line in wrapped:
                calc_surf = self.text_font.render(line, True, (220, 220, 220))
                self.screen.blit(calc_surf, (x_pos + 5, y_pos))
                y_pos += 13
            
            # Total
            total_surf = self.sub_header_font.render(f"= {max_pcu:.1f} Total PCU", True, (255, 255, 80))
            self.screen.blit(total_surf, (x_pos + 5, y_pos))
            y_pos += 18
        else:
            no_traffic = self.sub_header_font.render("Waiting for Traffic...", True, (150, 150, 150))
            self.screen.blit(no_traffic, (x_pos, y_pos))
            y_pos += 30
        
        # Separator
        pygame.draw.line(self.screen, (80, 80, 80),
                        (tr_x + 8, y_pos), (tr_x + box_width - 8, y_pos), 1)
        y_pos += 8
        
        # All lanes
        lanes_header = self.text_font.render("All Lanes:", True, (180, 180, 180))
        self.screen.blit(lanes_header, (x_pos, y_pos))
        y_pos += 14
        
        for lane_name in ['North', 'South', 'East', 'West']:
            count = densities[lane_name]
            pcu, _ = pcu_values[lane_name]
            is_priority = (lane_name == max_lane and max_pcu > 0)
            
            text = f"{lane_name:5}: {count:2} veh | PCU: {pcu:4.1f}"
            color = (255, 200, 100) if is_priority else (160, 160, 160)
            
            line_surf = self.text_font.render(text, True, color)
            self.screen.blit(line_surf, (x_pos + 5, y_pos))
            y_pos += 14
        
        # ===== BOTTOM-LEFT: CONTROLS =====
        bl_x = margin
        bl_y = HEIGHT - 150
        bl_box = pygame.Surface((box_width, 130), pygame.SRCALPHA)
        bl_box.fill((0, 0, 0, 200))
        self.screen.blit(bl_box, (bl_x, bl_y))
        
        y_pos = bl_y + 8
        x_pos = bl_x + 12
        
        # Controls header
        controls_header = self.header_font.render("CONTROLS", True, (200, 200, 200))
        self.screen.blit(controls_header, (x_pos, y_pos))
        y_pos += 20
        
        # Control list
        controls = [
            "[Space] Speed: 1x / 60x",
            "[1] Time: Jump to 8AM",
            "[2] Time: Jump to 2PM",
            "[3] Time: Jump to 6PM"
        ]
        
        for control in controls:
            ctrl_surf = self.text_font.render(control, True, (170, 170, 170))
            self.screen.blit(ctrl_surf, (x_pos + 5, y_pos))
            y_pos += 15


        pcu_text = f"PCU - N:{round(self.north_pcu, 1)} S:{round(self.south_pcu, 1)} E:{round(self.east_pcu, 1)} W:{round(self.west_pcu, 1)}"
        pcu_surf = self.font.render(pcu_text, True, (150, 150, 150))
        self.screen.blit(pcu_surf, (20, HEIGHT - 40))
        
        # --- Speed Dashboard (Bottom Right) ---
        speed_box_w, speed_box_h = 240, 60
        speed_x = WIDTH - speed_box_w - 20
        speed_y = HEIGHT - speed_box_h - 20
        
        # Determine Visuals based on Speed
        if self.time_scale > 1.0:
            # TURBO MODE
            bg_color = (255, 0, 0) # Bright Red
            text_str = "SPEED: 60x (TURBO)"
            icon_str = ">>>"
            text_color = (255, 255, 255)
        else:
            # REAL-TIME
            bg_color = (0, 100, 0) # Dark Green
            text_str = "SPEED: 1x (REAL-TIME)"
            icon_str = ">"
            text_color = (255, 255, 255)
            
        # Draw Box
        pygame.draw.rect(self.screen, bg_color, (speed_x, speed_y, speed_box_w, speed_box_h), border_radius=5)
        
        # Draw Text & Icon
        speed_surf = self.large_font.render(f"{icon_str} {text_str}", True, text_color)
        text_rect = speed_surf.get_rect(center=(speed_x + speed_box_w//2, speed_y + speed_box_h//2))
        self.screen.blit(speed_surf, text_rect)
        
        # Recording Indicator
        if self.is_recording:
            # Blinking Red Circle or [REC] text logic
            # Let's put a small blinking circle in top-right of the speed box
            if int(self.sim_time * 4) % 2 == 0: # Faster blink
                pygame.draw.circle(self.screen, (255, 0, 0), (speed_x + speed_box_w - 10, speed_y + 10), 5)
            
            rec_surf = self.font.render("[REC]", True, (255, 255, 255))
            self.screen.blit(rec_surf, (speed_x + 5, speed_y + 5))

        pygame.display.flip()

    def run(self):
        while self.running:
            # Event Handling
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    # Turbo Mode Toggle
                    if event.key == pygame.K_SPACE:
                        if self.time_scale == 1.0:
                            self.time_scale = 60.0 # Updated to 60x per request
                        else:
                            self.time_scale = 1.0
                    # Time Jumping
                    current_day_offset = (self.sim_time // 86400) * 86400
                    if event.key == pygame.K_1: # 08:00 AM
                        self.sim_time = current_day_offset + 8 * 3600
                        print(f"Time Jumped to 08:00 ({self.sim_time:.1f}s)")
                    elif event.key == pygame.K_2: # 14:00 (2 PM)
                        self.sim_time = current_day_offset + 14 * 3600
                        print(f"Time Jumped to 14:00 ({self.sim_time:.1f}s)")
                    elif event.key == pygame.K_3: # 18:00 (6 PM)
                        self.sim_time = current_day_offset + 18 * 3600
                        print(f"Time Jumped to 18:00 ({self.sim_time:.1f}s)")
            if FAST_MODE:
                for _ in range(PHYSICS_STEPS_PER_FRAME): self.step()
                self.draw()
            else:
                self.step()
                self.draw()
                self.clock.tick(FPS)
        pygame.quit()

if __name__ == "__main__":
    sim = TrafficSimulation()
    sim.run()