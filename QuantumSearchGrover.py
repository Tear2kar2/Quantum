import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext, filedialog
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import time
import threading
import random
import math
import json
import csv
import string

# Import quantum libraries
try:
    from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, transpile
    from qiskit_aer import AerSimulator
    from qiskit_aer.noise import NoiseModel, depolarizing_error

    QUANTUM_AVAILABLE = True
except ImportError:
    QUANTUM_AVAILABLE = False


class DatasetManager:
    """Enhanced dataset management with multiple data types"""

    def __init__(self):
        self.current_dataset = []
        self.dataset_type = 'sequential'
        self.dataset_mapping = {}

    def generate_sequential_dataset(self, size):
        self.current_dataset = list(range(size))
        self.dataset_mapping = {i: i for i in range(size)}
        self.dataset_type = 'sequential'
        return self.current_dataset

    def generate_random_integers(self, size, min_val=0, max_val=10000):
        self.current_dataset = [random.randint(min_val, max_val) for _ in range(size)]
        self.dataset_mapping = {val: i for i, val in enumerate(self.current_dataset)}
        self.dataset_type = 'random_integers'
        return self.current_dataset

    def generate_random_strings(self, size, length=5):
        strings = set()
        while len(strings) < size:
            string_val = ''.join(random.choices(string.ascii_uppercase + string.digits, k=length))
            strings.add(string_val)
        self.current_dataset = list(strings)
        self.dataset_mapping = {val: i for i, val in enumerate(self.current_dataset)}
        self.dataset_type = 'random_strings'
        return self.current_dataset

    def generate_mixed_dataset(self, size):
        dataset = []
        for i in range(size):
            choice = random.choice(['int', 'float', 'string'])
            if choice == 'int':
                dataset.append(random.randint(0, 1000))
            elif choice == 'float':
                dataset.append(round(random.uniform(0, 100), 2))
            else:
                dataset.append(''.join(random.choices(string.ascii_letters, k=4)))
        self.current_dataset = dataset
        self.dataset_mapping = {val: i for i, val in enumerate(dataset)}
        self.dataset_type = 'mixed'
        return self.current_dataset

    def generate_sorted_integers(self, size):
        numbers = sorted([random.randint(1, size * 5) for _ in range(size)])
        self.current_dataset = numbers
        self.dataset_mapping = {val: i for i, val in enumerate(numbers)}
        self.dataset_type = 'sorted_integers'
        return self.current_dataset

    def generate_fibonacci_dataset(self, size):
        fib = [0, 1]
        while len(fib) < size:
            fib.append(fib[-1] + fib[-2])
        self.current_dataset = fib[:size]
        self.dataset_mapping = {val: i for i, val in enumerate(self.current_dataset)}
        self.dataset_type = 'fibonacci'
        return self.current_dataset

    def generate_prime_dataset(self, size):
        def is_prime(n):
            if n < 2:
                return False
            for i in range(2, int(n ** 0.5) + 1):
                if n % i == 0:
                    return False
            return True

        primes = []
        num = 2
        while len(primes) < size:
            if is_prime(num):
                primes.append(num)
            num += 1
        self.current_dataset = primes
        self.dataset_mapping = {val: i for i, val in enumerate(primes)}
        self.dataset_type = 'prime_numbers'
        return self.current_dataset

    def generate_powers_dataset(self, size, base=2):
        powers = [base ** i for i in range(size)]
        self.current_dataset = powers
        self.dataset_mapping = {val: i for i, val in enumerate(powers)}
        self.dataset_type = f'powers_of_{base}'
        return self.current_dataset

    def load_from_file(self, filepath):
        try:
            if filepath.endswith('.csv'):
                with open(filepath, 'r', encoding='utf-8') as f:
                    reader = csv.reader(f)
                    self.current_dataset = [row[0] if row else '' for row in reader]
            elif filepath.endswith('.json'):
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        self.current_dataset = data
                    else:
                        self.current_dataset = list(data.values())
            else:
                with open(filepath, 'r', encoding='utf-8') as f:
                    self.current_dataset = [line.strip() for line in f if line.strip()]
            self.dataset_mapping = {val: i for i, val in enumerate(self.current_dataset)}
            self.dataset_type = 'file'
            return self.current_dataset
        except Exception as e:
            raise Exception(f"Error loading file: {str(e)}")

    def set_custom_dataset(self, items):
        self.current_dataset = items
        self.dataset_mapping = {val: i for i, val in enumerate(items)}
        self.dataset_type = 'custom'
        return self.current_dataset

    def find_item_index(self, item):
        try:
            if self.dataset_type == 'sequential' and isinstance(item, int):
                return item if 0 <= item < len(self.current_dataset) else None
            return self.dataset_mapping.get(item, None)
        except:
            return None

    def get_dataset_info(self):
        sample_data = self.current_dataset[:10] if len(self.current_dataset) <= 10 else self.current_dataset[:5] + [
            '...'] + self.current_dataset[-5:]
        return {
            'size': len(self.current_dataset),
            'type': self.dataset_type,
            'sample': sample_data,
            'unique_count': len(set(map(str, self.current_dataset)))
        }


class QuantumGroverEngine:
    def __init__(self, n_qubits, target_indices, mode='theoretical', dataset_manager=None):
        self.n_qubits = n_qubits
        self.n_items = 2 ** n_qubits
        self.target_indices = target_indices
        self.n_solutions = len(target_indices)
        self.mode = mode
        self.dataset_manager = dataset_manager

        if self.n_solutions > 0:
            theoretical_optimal = int(np.pi * np.sqrt(self.n_items / self.n_solutions) / 4)
            self.optimal_iterations = max(1, theoretical_optimal)
        else:
            self.optimal_iterations = 1

        if QUANTUM_AVAILABLE:
            self.simulator = AerSimulator()
            if mode == 'realistic':
                self.noise_model = self.create_noise_model()
            else:
                self.noise_model = None

    def create_noise_model(self):
        noise_model = NoiseModel()
        single_qubit_error = depolarizing_error(0.005, 1)
        two_qubit_error = depolarizing_error(0.05, 2)
        noise_model.add_all_qubit_quantum_error(single_qubit_error, ['h', 'x', 'z'])
        noise_model.add_all_qubit_quantum_error(two_qubit_error, ['cx', 'mcx'])
        return noise_model

    def create_oracle(self):
        oracle = QuantumCircuit(self.n_qubits)
        for target_idx in self.target_indices:
            target_binary = format(target_idx, f'0{self.n_qubits}b')
            for i, bit in enumerate(reversed(target_binary)):
                if bit == '0':
                    oracle.x(i)
            if self.n_qubits > 1:
                oracle.h(self.n_qubits - 1)
                oracle.mcx(list(range(self.n_qubits - 1)), self.n_qubits - 1)
                oracle.h(self.n_qubits - 1)
            else:
                oracle.z(0)
            for i, bit in enumerate(reversed(target_binary)):
                if bit == '0':
                    oracle.x(i)
        return oracle

    def create_diffusion_operator(self):
        diffusion = QuantumCircuit(self.n_qubits)
        diffusion.h(range(self.n_qubits))
        diffusion.x(range(self.n_qubits))
        if self.n_qubits > 1:
            diffusion.h(self.n_qubits - 1)
            diffusion.mcx(list(range(self.n_qubits - 1)), self.n_qubits - 1)
            diffusion.h(self.n_qubits - 1)
        else:
            diffusion.z(0)
        diffusion.x(range(self.n_qubits))
        diffusion.h(range(self.n_qubits))
        return diffusion

    def create_grover_circuit(self):
        qreg = QuantumRegister(self.n_qubits, 'q')
        creg = ClassicalRegister(self.n_qubits, 'c')
        circuit = QuantumCircuit(qreg, creg)
        circuit.h(qreg)
        circuit.barrier()
        oracle = self.create_oracle()
        diffusion = self.create_diffusion_operator()
        for i in range(self.optimal_iterations):
            circuit.compose(oracle, qreg, inplace=True)
            circuit.barrier()
            circuit.compose(diffusion, qreg, inplace=True)
            circuit.barrier()
        circuit.measure(qreg, creg)
        return circuit

    def calculate_theoretical_success_rate(self):
        if self.n_solutions == 0:
            return 0
        sin_theta = np.sqrt(self.n_solutions / self.n_items)
        theta = np.arcsin(sin_theta)
        final_amplitude = np.sin((2 * self.optimal_iterations + 1) * theta)
        success_probability = min(self.n_solutions * (final_amplitude ** 2), 1.0)
        return success_probability

    def run_quantum_search(self, shots=4096):
        """Chạy quantum search"""

        # Tính toán grover trace (không display)
        grover_trace = self.simulate_grover_iterations_detailed()

        if not QUANTUM_AVAILABLE:
            result = self.simulate_theoretical()
            result['grover_trace'] = grover_trace
            return result

        try:
            circuit = self.create_grover_circuit()

            if self.mode == 'realistic':
                transpiled = transpile(circuit, self.simulator, optimization_level=1)
                circuit_depth = transpiled.depth()
                gate_count = transpiled.count_ops()

                # ⏱️ CHỈ ĐO THỜI GIAN CHẠY QUANTUM SIMULATOR
                start_time = time.time()
                job = self.simulator.run(transpiled, shots=shots, noise_model=self.noise_model)
                result = job.result()
                end_time = time.time()

                # Xử lý kết quả
                counts = result.get_counts()
                success_count = 0
                found_targets = []

                for state_binary, count in counts.items():
                    state_decimal = int(state_binary, 2)
                    if state_decimal in self.target_indices:
                        success_count += count
                        if state_decimal not in found_targets:
                            found_targets.append(state_decimal)

                actual_success_rate = success_count / shots
                theoretical_success_rate = self.calculate_theoretical_success_rate()
                noise_degradation = actual_success_rate / theoretical_success_rate if theoretical_success_rate > 0 else 0

                return {
                    'found_targets': found_targets,
                    'success_rate': actual_success_rate,
                    'theoretical_success_rate': theoretical_success_rate,
                    'noise_degradation': noise_degradation,
                    'measurement_counts': counts,
                    'total_shots': shots,
                    'iterations': self.optimal_iterations,
                    'circuit_depth': circuit_depth,
                    'gate_count': gate_count,
                    'quantum_time': end_time - start_time,  # ⏱️ Thời gian thuần quantum
                    'mode': 'realistic',
                    'is_quantum': True,
                    'target_indices': self.target_indices,
                    'grover_trace': grover_trace
                }
            else:
                # Theoretical mode
                transpiled = transpile(circuit, self.simulator)

                start_time = time.time()
                job = self.simulator.run(transpiled, shots=shots)
                result = job.result()
                end_time = time.time()

                counts = result.get_counts()
                success_count = 0
                found_targets = []

                for state_binary, count in counts.items():
                    state_decimal = int(state_binary, 2)
                    if state_decimal in self.target_indices:
                        success_count += count
                        if state_decimal not in found_targets:
                            found_targets.append(state_decimal)

                success_rate = success_count / shots

                return {
                    'found_targets': found_targets,
                    'success_rate': success_rate,
                    'measurement_counts': counts,
                    'total_shots': shots,
                    'iterations': self.optimal_iterations,
                    'quantum_time': end_time - start_time,  # ⏱️ Thời gian thuần quantum
                    'mode': 'theoretical',
                    'is_quantum': True,
                    'target_indices': self.target_indices,
                    'grover_trace': grover_trace
                }

        except Exception as e:
            print(f"Quantum simulation failed: {e}")
            result = self.simulate_theoretical()
            result['grover_trace'] = grover_trace
            return result

    def simulate_theoretical(self):
        theoretical_success_rate = self.calculate_theoretical_success_rate()
        found_targets = []
        if theoretical_success_rate > 0.3:
            for target in self.target_indices:
                if random.random() < theoretical_success_rate:
                    found_targets.append(target)

        return {
            'found_targets': found_targets,
            'success_rate': theoretical_success_rate,
            'iterations': self.optimal_iterations,
            'mode': 'theoretical_fallback',
            'is_quantum': False,
            'target_indices': self.target_indices
        }

    def simulate_grover_iterations_detailed(self):
        """Mô phỏng chi tiết từng iteration của Grover"""
        if self.n_solutions == 0:
            return []

        sin_theta = np.sqrt(self.n_solutions / self.n_items)
        theta = np.arcsin(sin_theta)

        iterations_trace = []

        #Khởi tạo superposition
        initial_amplitude = 1 / np.sqrt(self.n_items)

        initial_target_probability = self.n_solutions * (initial_amplitude ** 2)

        iterations_trace.append({
            'iteration': 0,
            'phase': 'Initialization',
            'description': 'Apply Hadamard gates → Equal superposition',
            'target_amplitude': initial_amplitude,
            'target_probability': initial_target_probability,
            'all_amplitudes': {
                'targets': [initial_amplitude] * self.n_solutions,
                'non_targets': [initial_amplitude] * (self.n_items - self.n_solutions)
            }
        })

        # Từng iteration Grover
        for i in range(1, self.optimal_iterations + 1):
            # Sau Oracle (phase flip)
            angle_after_oracle = (2 * i - 1) * theta
            target_amp_after_oracle = np.sin(angle_after_oracle)


            n_non_targets = self.n_items - self.n_solutions
            if n_non_targets > 0:
                # Từ công thức bảo toàn xác suất
                non_target_amp_squared = (1 - self.n_solutions * (target_amp_after_oracle ** 2)) / n_non_targets
                non_target_amp_after_oracle = np.sqrt(max(0, non_target_amp_squared))
            else:
                non_target_amp_after_oracle = 0

            oracle_step = {
                'iteration': i,
                'phase': f'Oracle #{i}',
                'description': f'Phase flip marked states (targets × -1)',
                'target_amplitude': -target_amp_after_oracle if i > 0 else target_amp_after_oracle,
                'non_target_amplitude': non_target_amp_after_oracle,
                'target_probability': self.n_solutions * (target_amp_after_oracle ** 2),  # ✅ Tổng xác suất
                'operation': 'Phase inversion on target states'
            }

            # Sau Diffusion (inversion about average)
            angle_after_diffusion = (2 * i + 1) * theta
            target_amp_after_diffusion = np.sin(angle_after_diffusion)


            if n_non_targets > 0:
                non_target_amp_squared = (1 - self.n_solutions * (target_amp_after_diffusion ** 2)) / n_non_targets
                non_target_amp_after_diffusion = np.sqrt(max(0, non_target_amp_squared))
            else:
                non_target_amp_after_diffusion = 0

            diffusion_step = {
                'iteration': i,
                'phase': f'Diffusion #{i}',
                'description': 'Inversion about average → Amplitude amplification',
                'target_amplitude': target_amp_after_diffusion,
                'non_target_amplitude': non_target_amp_after_diffusion,
                'target_probability': self.n_solutions * (target_amp_after_diffusion ** 2),  # ✅ Tổng xác suất
                'amplification': target_amp_after_diffusion / initial_amplitude,
                'operation': 'Reflect about average amplitude'
            }

            iterations_trace.append(oracle_step)
            iterations_trace.append(diffusion_step)

        return iterations_trace


class UnifiedQuantumSearchApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Grover Algorithm Comparision")
        self.root.geometry("1500x900")
        self.root.configure(bg='#1a1a2e')

        self.is_running = False
        self.classical_steps = []

        self.dataset_manager = DatasetManager()

        self.current_classical_result = None
        self.current_quantum_result = None
        self.current_mode = None
        self.visual_window = None

        self.dataset_sizes = {
            'tiny': 16,
            'small': 64,
            'medium': 256,
            'large': 512,
            'xlarge': 1024,
            'classical_10k': 10000,
            'classical_100k': 100000,
        }

        self.setup_ui()

    def setup_ui(self):
        self.setup_styles()
        main_frame = ttk.Frame(self.root, style='Main.TFrame')
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.setup_title_section(main_frame)
        self.setup_main_action_buttons(main_frame)
        self.setup_enhanced_control_panel(main_frame)
        self.setup_improved_content_area(main_frame)

    def setup_main_action_buttons(self, parent):
        action_bar = ttk.Frame(parent, style='Control.TFrame', relief='raised', borderwidth=2)
        action_bar.pack(fill=tk.X, pady=5, padx=5)

        left_buttons = ttk.Frame(action_bar, style='Main.TFrame')
        left_buttons.pack(side=tk.LEFT, padx=10, pady=10)

        self.start_btn = ttk.Button(left_buttons, text="Start Comparison",
                                    command=self.start_comparison, width=18)
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = ttk.Button(left_buttons, text="Stop",
                                   command=self.stop_comparison, state='disabled', width=10)
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        self.reset_btn = ttk.Button(left_buttons, text="Reset",
                                    command=self.reset_all, width=10)
        self.reset_btn.pack(side=tk.LEFT, padx=5)

        right_buttons = ttk.Frame(action_bar, style='Main.TFrame')
        right_buttons.pack(side=tk.RIGHT, padx=10, pady=10)

        self.results_window_btn = ttk.Button(right_buttons, text="Results Window",
                                             command=self.open_results_window, width=16)
        self.results_window_btn.pack(side=tk.LEFT, padx=5)

        self.visual_analysis_btn = ttk.Button(right_buttons, text="Visual Analysis",
                                              command=self.open_visual_analysis_window, width=16)
        self.visual_analysis_btn.pack(side=tk.LEFT, padx=5)

        progress_frame = ttk.Frame(action_bar, style='Main.TFrame')
        progress_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=20, pady=10)

        ttk.Label(progress_frame, text="Progress:", style='Header.TLabel').pack(side=tk.LEFT, padx=5)

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var,
                                            length=300, mode='determinate')
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=5)

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('Main.TFrame', background='#1a1a2e')
        style.configure('Title.TLabel', font=('Arial', 20, 'bold'),
                        foreground='white', background='#1a1a2e')
        style.configure('Subtitle.TLabel', font=('Arial', 12),
                        foreground='#cccccc', background='#1a1a2e')
        style.configure('Header.TLabel', font=('Arial', 11, 'bold'),
                        foreground='white', background='#1a1a2e')
        style.configure('Control.TFrame', background='#16213e',
                        borderwidth=2, relief='solid')
        style.configure('Mode.TLabelframe', background='#2d1b69',
                        foreground='white', font=('Arial', 10, 'bold'))
        style.configure('Dataset.TLabelframe', background='#1b2d1b',
                        foreground='white', font=('Arial', 10, 'bold'))
        style.configure('Status.TLabel', font=('Arial', 10, 'bold'),
                        foreground='#00ff88', background='#1a1a2e')
        style.configure('Warning.TLabel', font=('Arial', 10, 'bold'),
                        foreground='#ffa500', background='#1a1a2e')

    def setup_title_section(self, parent):
        title_frame = ttk.Frame(parent, style='Main.TFrame')
        title_frame.pack(fill=tk.X, pady=10)

        title_text = "Grover Algorithm Comparision"
        title_label = ttk.Label(title_frame, text=title_text, style='Title.TLabel')
        title_label.pack()

        if QUANTUM_AVAILABLE:
            subtitle = "Sequential | Random | Custom | File | Mathematical Datasets"
            style = 'Status.TLabel'
        else:
            subtitle = "Theoretical Mode Only - Install Qiskit for Realistic Simulation"
            style = 'Warning.TLabel'

        subtitle_label = ttk.Label(title_frame, text=subtitle, style=style)
        subtitle_label.pack(pady=5)

    def setup_enhanced_control_panel(self, parent):
        control_container = ttk.Frame(parent, style='Main.TFrame')
        control_container.pack(fill=tk.X, pady=5, padx=5)

        toggle_bar = ttk.Frame(control_container, style='Main.TFrame')
        toggle_bar.pack(fill=tk.X, pady=5)

        self.control_panel_visible = tk.BooleanVar(value=True)
        self.toggle_control_btn = ttk.Button(toggle_bar, text="Hide Control Panel",
                                             command=self.toggle_control_panel,
                                             width=25)
        self.toggle_control_btn.pack(side=tk.LEFT, padx=10)

        self.quick_status_frame = ttk.Frame(toggle_bar, style='Main.TFrame')
        self.quick_status_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=20)

        ttk.Label(self.quick_status_frame, text="Mode:",
                  style='Header.TLabel').pack(side=tk.LEFT, padx=5)
        self.quick_mode_label = ttk.Label(self.quick_status_frame, text="Theoretical",
                                          style='Status.TLabel')
        self.quick_mode_label.pack(side=tk.LEFT, padx=5)

        ttk.Label(self.quick_status_frame, text="| Dataset:",
                  style='Header.TLabel').pack(side=tk.LEFT, padx=10)
        self.quick_dataset_label = ttk.Label(self.quick_status_frame, text="Sequential (medium)",
                                             style='Status.TLabel')
        self.quick_dataset_label.pack(side=tk.LEFT, padx=5)

        ttk.Label(self.quick_status_frame, text="| Target:",
                  style='Header.TLabel').pack(side=tk.LEFT, padx=10)
        self.quick_target_label = ttk.Label(self.quick_status_frame, text="Not set",
                                            style='Warning.TLabel')
        self.quick_target_label.pack(side=tk.LEFT, padx=5)

        self.control_frame = ttk.LabelFrame(control_container, text="Control Panel",
                                            style='Control.TFrame')
        self.control_frame.pack(fill=tk.X, pady=5, ipady=15)

        self.setup_mode_selection(self.control_frame)
        self.setup_dataset_type_selection(self.control_frame)
        self.setup_dataset_configuration(self.control_frame)
        self.setup_target_selection(self.control_frame)
        self.setup_action_buttons(self.control_frame)
        self.setup_options_controls(self.control_frame)

    def toggle_control_panel(self):
        if self.control_panel_visible.get():
            self.control_frame.pack_forget()
            self.toggle_control_btn.config(text="Show Control Panel")
            self.control_panel_visible.set(False)
        else:
            self.control_frame.pack(fill=tk.X, pady=5, ipady=15)
            self.toggle_control_btn.config(text="Hide Control Panel")
            self.control_panel_visible.set(True)

    def update_quick_status(self):
        if hasattr(self, 'quick_mode_label'):
            mode = self.mode_var.get()
            self.quick_mode_label.config(text=mode.title())

        if hasattr(self, 'quick_dataset_label'):
            dataset_type = self.dataset_type_var.get()
            dataset_size = self.dataset_size_var.get().split()[0]
            type_names = {
                'sequential': 'Seq', 'random_integers': 'Rand', 'random_strings': 'Str',
                'mixed': 'Mix', 'sorted_integers': 'Sort', 'fibonacci': 'Fib',
                'prime_numbers': 'Prime', 'powers_of_2': 'Pow2', 'powers_of_3': 'Pow3',
                'custom': 'Custom', 'file': 'File'
            }
            self.quick_dataset_label.config(text=f"{type_names.get(dataset_type, 'Unk')} ({dataset_size})")

        if hasattr(self, 'quick_target_label'):
            target = self.target_var.get() if hasattr(self, 'target_var') else ""
            if target:
                target_display = target if len(target) <= 20 else target[:17] + "..."
                self.quick_target_label.config(text=target_display, foreground='#00ff88')
            else:
                self.quick_target_label.config(text="Not set", foreground='#ffa500')

    def setup_mode_selection(self, parent):
        mode_frame = ttk.LabelFrame(parent, text="Simulation Mode", style='Mode.TLabelframe')
        mode_frame.pack(fill=tk.X, padx=10, pady=10)

        self.mode_var = tk.StringVar(value='theoretical')

        mode_desc_frame = ttk.Frame(mode_frame, style='Main.TFrame')
        mode_desc_frame.pack(fill=tk.X, padx=10, pady=10)

        theoretical_frame = ttk.Frame(mode_desc_frame, style='Main.TFrame')
        theoretical_frame.pack(fill=tk.X, pady=5)

        ttk.Radiobutton(theoretical_frame, text="Theoretical Mode",
                        variable=self.mode_var, value='theoretical',
                        command=self.on_mode_change).pack(side=tk.LEFT)

        ttk.Label(theoretical_frame, text="Perfect quantum simulation",
                  style='Subtitle.TLabel').pack(side=tk.LEFT, padx=20)

        realistic_frame = ttk.Frame(mode_desc_frame, style='Main.TFrame')
        realistic_frame.pack(fill=tk.X, pady=5)

        realistic_radio = ttk.Radiobutton(realistic_frame, text="Realistic Mode",
                                          variable=self.mode_var, value='realistic',
                                          command=self.on_mode_change)
        realistic_radio.pack(side=tk.LEFT)

        if QUANTUM_AVAILABLE:
            ttk.Label(realistic_frame, text="With noise and hardware limitations",
                      style='Subtitle.TLabel').pack(side=tk.LEFT, padx=20)
        else:
            ttk.Label(realistic_frame, text="Requires Qiskit",
                      style='Warning.TLabel').pack(side=tk.LEFT, padx=20)
            realistic_radio.configure(state='disabled')

    def setup_dataset_type_selection(self, parent):
        dataset_type_frame = ttk.LabelFrame(parent, text="Dataset Type",
                                            style='Dataset.TLabelframe')
        dataset_type_frame.pack(fill=tk.X, padx=10, pady=10)

        self.dataset_type_var = tk.StringVar(value='sequential')
        self.dataset_selection_visible = tk.BooleanVar(value=False)

        toggle_frame = ttk.Frame(dataset_type_frame, style='Main.TFrame')
        toggle_frame.pack(fill=tk.X, padx=10, pady=5)

        self.toggle_dataset_btn = ttk.Button(toggle_frame, text="Show Dataset Types",
                                             command=self.toggle_dataset_selection)
        self.toggle_dataset_btn.pack(side=tk.LEFT)

        ttk.Label(toggle_frame, text="Current:",
                  style='Subtitle.TLabel').pack(side=tk.LEFT, padx=20)

        self.current_dataset_label = ttk.Label(toggle_frame, text="Sequential",
                                               style='Header.TLabel')
        self.current_dataset_label.pack(side=tk.LEFT)

        self.dataset_types_frame = ttk.Frame(dataset_type_frame, style='Main.TFrame')

        dataset_types = [
            ('sequential', 'Sequential', 'Numbers 0,1,2...'),
            ('random_integers', 'Random Int', 'Unsorted numbers'),
            ('random_strings', 'Random Str', 'Text data'),
            ('mixed', 'Mixed', 'Numbers + strings'),
            ('sorted_integers', 'Sorted Int', 'Sorted numbers'),
            ('fibonacci', 'Fibonacci', 'Fib sequence'),
            ('prime_numbers', 'Primes', 'Prime numbers'),
            ('powers_of_2', 'Powers 2', '1,2,4,8...'),
            ('powers_of_3', 'Powers 3', '1,3,9,27...'),
            ('custom', 'Custom', 'Manual input'),
            ('file', 'File', 'Load from file')
        ]

        left_column = ttk.Frame(self.dataset_types_frame, style='Main.TFrame')
        left_column.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        right_column = ttk.Frame(self.dataset_types_frame, style='Main.TFrame')
        right_column.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5)

        for idx, (value, label, desc) in enumerate(dataset_types):
            parent_col = left_column if idx < 6 else right_column
            frame = ttk.Frame(parent_col, style='Main.TFrame')
            frame.pack(fill=tk.X, pady=1)

            ttk.Radiobutton(frame, text=label, variable=self.dataset_type_var,
                            value=value, command=self.on_dataset_type_change).pack(side=tk.LEFT)
            ttk.Label(frame, text=desc, style='Subtitle.TLabel',
                      font=('Arial', 8)).pack(side=tk.LEFT, padx=10)

    def toggle_dataset_selection(self):
        if self.dataset_selection_visible.get():
            self.dataset_types_frame.pack_forget()
            self.toggle_dataset_btn.config(text="Show Dataset Types")
            self.dataset_selection_visible.set(False)
        else:
            self.dataset_types_frame.pack(fill=tk.X, padx=10, pady=10)
            self.toggle_dataset_btn.config(text="Hide Dataset Types")
            self.dataset_selection_visible.set(True)

    def setup_dataset_configuration(self, parent):
        config_frame = ttk.Frame(parent, style='Main.TFrame')
        config_frame.pack(fill=tk.X, padx=10, pady=10)

        size_frame = ttk.Frame(config_frame, style='Main.TFrame')
        size_frame.pack(fill=tk.X, pady=5)

        ttk.Label(size_frame, text="Dataset Size:", style='Header.TLabel').pack(side=tk.LEFT)

        self.dataset_size_var = tk.StringVar(value='medium')
        self.dataset_size_combo = ttk.Combobox(size_frame, textvariable=self.dataset_size_var, width=25)
        self.update_dataset_size_options()
        self.dataset_size_combo.pack(side=tk.LEFT, padx=10)

        ttk.Button(size_frame, text="Generate Dataset",
                   command=self.generate_dataset).pack(side=tk.LEFT, padx=10)

        self.custom_input_frame = ttk.Frame(config_frame, style='Main.TFrame')
        ttk.Label(self.custom_input_frame, text="Custom Data:",
                  style='Header.TLabel').pack(side=tk.LEFT)
        self.custom_data_var = tk.StringVar()
        self.custom_data_entry = ttk.Entry(self.custom_input_frame, textvariable=self.custom_data_var, width=40)
        self.custom_data_entry.pack(side=tk.LEFT, padx=10)

        self.file_input_frame = ttk.Frame(config_frame, style='Main.TFrame')
        ttk.Label(self.file_input_frame, text="File:", style='Header.TLabel').pack(side=tk.LEFT)
        self.file_path_var = tk.StringVar()
        self.file_path_entry = ttk.Entry(self.file_input_frame, textvariable=self.file_path_var, width=35)
        self.file_path_entry.pack(side=tk.LEFT, padx=5)
        ttk.Button(self.file_input_frame, text="Browse", command=self.browse_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.file_input_frame, text="Load", command=self.load_file).pack(side=tk.LEFT, padx=5)

        info_frame = ttk.Frame(config_frame, style='Main.TFrame')
        info_frame.pack(fill=tk.X, pady=10)
        self.dataset_info_text = tk.Text(info_frame, height=4, width=80,
                                         bg='#0d1b2a', fg='#cccccc', font=('Consolas', 9))
        self.dataset_info_text.pack(fill=tk.X)

        self.on_dataset_type_change()

    def setup_target_selection(self, parent):
        target_frame = ttk.Frame(parent, style='Main.TFrame')
        target_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(target_frame, text="Target Items:", style='Header.TLabel').pack(side=tk.LEFT)

        self.target_var = tk.StringVar()
        self.target_var.trace('w', lambda *args: self.update_quick_status())
        self.target_entry = ttk.Entry(target_frame, textvariable=self.target_var, width=40)
        self.target_entry.pack(side=tk.LEFT, padx=10)

        ttk.Label(target_frame, text="(exact values)", style='Subtitle.TLabel').pack(side=tk.LEFT, padx=5)

        random_frame = ttk.Frame(target_frame, style='Main.TFrame')
        random_frame.pack(side=tk.RIGHT, padx=10)
        ttk.Button(random_frame, text="Random 1", command=self.generate_random_single_target).pack(side=tk.LEFT, padx=2)
        ttk.Button(random_frame, text="Random Few", command=self.generate_random_multiple_targets).pack(side=tk.LEFT,
                                                                                                        padx=2)

    def setup_action_buttons(self, parent):
        button_frame = ttk.Frame(parent, style='Main.TFrame')
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        indicator_frame = ttk.Frame(button_frame, style='Main.TFrame')
        indicator_frame.pack(side=tk.LEFT, padx=10)

        self.mode_indicator = ttk.Label(indicator_frame, text="Mode: Theoretical", style='Status.TLabel')
        self.mode_indicator.pack(side=tk.LEFT, pady=2, padx=10)

        self.dataset_indicator = ttk.Label(indicator_frame, text="Data: Sequential", style='Status.TLabel')
        self.dataset_indicator.pack(side=tk.LEFT, pady=2, padx=10)

    def setup_options_controls(self, parent):
        options_frame = ttk.Frame(parent, style='Main.TFrame')
        options_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(options_frame, text="Animation Speed:", style='Header.TLabel').pack(side=tk.LEFT)
        self.speed_var = tk.DoubleVar(value=1.0)
        speed_scale = ttk.Scale(options_frame, from_=0.1, to=3.0, orient=tk.HORIZONTAL,
                                variable=self.speed_var, length=200)
        speed_scale.pack(side=tk.LEFT, padx=10)
        ttk.Label(options_frame, text="(slow to fast)", style='Subtitle.TLabel').pack(side=tk.LEFT, padx=5)

    def setup_improved_content_area(self, parent):
        content_frame = ttk.Frame(parent, style='Main.TFrame')
        content_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        self.paned_window = ttk.PanedWindow(content_frame, orient=tk.HORIZONTAL)
        self.paned_window.pack(fill=tk.BOTH, expand=True, padx=5)

        left_frame = ttk.LabelFrame(self.paned_window, text="Algorithm Execution")
        self.paned_window.add(left_frame, weight=3)
        self.setup_algorithm_notebook(left_frame)

        right_frame = ttk.LabelFrame(self.paned_window, text="Results & Analysis")
        self.paned_window.add(right_frame, weight=2)
        self.setup_improved_results_panel(right_frame)

    def setup_algorithm_notebook(self, parent):
        self.notebook = ttk.Notebook(parent)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        classical_frame = ttk.Frame(self.notebook)
        self.notebook.add(classical_frame, text="Classical Search")
        self.classical_text = scrolledtext.ScrolledText(classical_frame, height=15, width=55,
                                                        bg='#0f3460', fg='white', font=('Consolas', 10))
        self.classical_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.quantum_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.quantum_frame, text="Quantum Grover")
        self.quantum_text = scrolledtext.ScrolledText(self.quantum_frame, height=15, width=55,
                                                      bg='#2d1b69', fg='white', font=('Consolas', 10))
        self.quantum_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

    def setup_improved_results_panel(self, parent):
        toolbar_frame = ttk.Frame(parent)
        toolbar_frame.pack(fill=tk.X, padx=5, pady=5)

        ttk.Label(toolbar_frame, text="Font Size:").pack(side=tk.LEFT, padx=5)
        self.font_size_var = tk.IntVar(value=9)
        font_scale = ttk.Scale(toolbar_frame, from_=8, to=16, orient=tk.HORIZONTAL,
                               variable=self.font_size_var, length=150, command=self.update_results_font)
        font_scale.pack(side=tk.LEFT, padx=5)

        clear_btn = ttk.Button(toolbar_frame, text="Clear", command=self.clear_results)
        clear_btn.pack(side=tk.RIGHT, padx=5)

        self.results_text = scrolledtext.ScrolledText(parent, height=20, width=50, bg='#0d1b2a', fg='white',
                                                      font=('Consolas', 11), wrap=tk.WORD, insertbackground='white')
        self.results_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        self.results_text.tag_configure('title', font=('Consolas', 14, 'bold'), foreground='#00ff88')
        self.results_text.tag_configure('header', font=('Consolas', 12, 'bold'), foreground='#ffa500')
        self.results_text.tag_configure('success', font=('Consolas', 11, 'bold'), foreground='#00ff88')
        self.results_text.tag_configure('warning', font=('Consolas', 11, 'bold'), foreground='#ffa500')
        self.results_text.tag_configure('error', font=('Consolas', 11, 'bold'), foreground='#ff4444')

    def on_dataset_type_change(self):
        dataset_type = self.dataset_type_var.get()
        self.custom_input_frame.pack_forget()
        self.file_input_frame.pack_forget()

        if dataset_type == 'custom':
            self.custom_input_frame.pack(fill=tk.X, pady=5)
        elif dataset_type == 'file':
            self.file_input_frame.pack(fill=tk.X, pady=5)

        type_names = {'sequential': 'Sequential', 'random_integers': 'Random Int', 'random_strings': 'Random Str',
                      'mixed': 'Mixed', 'sorted_integers': 'Sorted', 'fibonacci': 'Fibonacci',
                      'prime_numbers': 'Primes', 'powers_of_2': 'Powers 2', 'powers_of_3': 'Powers 3',
                      'custom': 'Custom', 'file': 'File'}

        if hasattr(self, 'current_dataset_label'):
            self.current_dataset_label.config(text=type_names.get(dataset_type, 'Unknown'))
        if hasattr(self, 'dataset_indicator'):
            self.dataset_indicator.config(text=f"Data: {type_names.get(dataset_type, 'Unknown')}")

        if dataset_type not in ['custom', 'file']:
            self.generate_dataset()
        self.update_quick_status()

    def update_dataset_size_options(self):
        options = ['tiny (16)', 'small (64)', 'medium (256)', 'large (512)', 'xlarge (1024)',
                   'classical_10k (10K)', 'classical_100k (100K)']
        self.dataset_size_combo['values'] = options

    def generate_dataset(self):
        try:
            dataset_type = self.dataset_type_var.get()
            size_key = self.dataset_size_var.get().split()[0]
            size = self.dataset_sizes.get(size_key, 256)

            if dataset_type == 'sequential':
                self.dataset_manager.generate_sequential_dataset(size)
            elif dataset_type == 'random_integers':
                self.dataset_manager.generate_random_integers(size, 0, size * 10)
            elif dataset_type == 'random_strings':
                self.dataset_manager.generate_random_strings(size, 5)
            elif dataset_type == 'mixed':
                self.dataset_manager.generate_mixed_dataset(size)
            elif dataset_type == 'sorted_integers':
                self.dataset_manager.generate_sorted_integers(size)
            elif dataset_type == 'fibonacci':
                self.dataset_manager.generate_fibonacci_dataset(size)
            elif dataset_type == 'prime_numbers':
                self.dataset_manager.generate_prime_dataset(size)
            elif dataset_type == 'powers_of_2':
                self.dataset_manager.generate_powers_dataset(size, 2)
            elif dataset_type == 'powers_of_3':
                self.dataset_manager.generate_powers_dataset(size, 3)
            else:
                return

            self.update_dataset_info_display()
            if hasattr(self, 'target_var'):
                self.target_var.set('')
            self.update_quick_status()

        except Exception as e:
            messagebox.showerror("Dataset Generation Error", str(e))

    def browse_file(self):
        filetypes = [('CSV files', '*.csv'), ('JSON files', '*.json'),
                     ('Text files', '*.txt'), ('All files', '*.*')]
        filename = filedialog.askopenfilename(title="Select Dataset File", filetypes=filetypes)
        if filename:
            self.file_path_var.set(filename)

    def load_file(self):
        filepath = self.file_path_var.get().strip()
        if not filepath:
            messagebox.showerror("Error", "Please select a file first!")
            return
        try:
            dataset = self.dataset_manager.load_from_file(filepath)
            self.update_dataset_info_display()
            self.target_var.set('')
            messagebox.showinfo("Success", f"Loaded {len(dataset)} items!")
        except Exception as e:
            messagebox.showerror("File Load Error", str(e))

    def update_dataset_info_display(self):
        info = self.dataset_manager.get_dataset_info()
        info_text = f"""Dataset Type: {info['type']}
Size: {info['size']} items
Unique Values: {info['unique_count']}
Sample Data: {', '.join(map(str, info['sample']))}"""
        self.dataset_info_text.delete(1.0, tk.END)
        self.dataset_info_text.insert(1.0, info_text)

    def generate_random_single_target(self):
        if not self.dataset_manager.current_dataset:
            messagebox.showerror("Error", "No dataset loaded!")
            return
        target = random.choice(self.dataset_manager.current_dataset)
        self.target_var.set(str(target))

    def generate_random_multiple_targets(self):
        if not self.dataset_manager.current_dataset:
            messagebox.showerror("Error", "No dataset loaded!")
            return
        num_targets = random.randint(2, min(5, len(self.dataset_manager.current_dataset) // 10))
        targets = random.sample(self.dataset_manager.current_dataset, num_targets)
        self.target_var.set(','.join(map(str, targets)))

    def on_mode_change(self):
        mode = self.mode_var.get()
        if mode == 'realistic' and not QUANTUM_AVAILABLE:
            messagebox.showwarning("Mode Unavailable", "Realistic mode requires Qiskit")
            self.mode_var.set('theoretical')
            return

        mode_text = "Realistic" if mode == 'realistic' else "Theoretical"
        self.mode_indicator.config(text=f"Mode: {mode_text}")
        self.notebook.tab(1, text=f"Quantum Grover ({mode_text})")
        self.results_text.delete(1.0, tk.END)
        self.display_mode_info()
        self.update_quick_status()

    def parse_targets(self, target_str):
        if not target_str.strip():
            return []
        try:
            parts = [part.strip() for part in target_str.split(',')]
            targets = []
            for part in parts:
                if part:
                    found = False
                    for item in self.dataset_manager.current_dataset:
                        if str(item) == part:
                            targets.append(item)
                            found = True
                            break
                    if not found:
                        try:
                            num_target = int(part)
                            if (self.dataset_manager.dataset_type == 'sequential' and
                                    0 <= num_target < len(self.dataset_manager.current_dataset)):
                                targets.append(num_target)
                            else:
                                raise ValueError(f"Target '{part}' not found")
                        except ValueError:
                            raise ValueError(f"Target '{part}' not found")
            return list(set(targets))
        except Exception as e:
            raise ValueError(str(e))

    def start_comparison(self):
        if not self.target_var.get():
            messagebox.showerror("Error", "Please enter target items!")
            return
        if not self.dataset_manager.current_dataset:
            messagebox.showerror("Error", "No dataset loaded!")
            return

        try:
            targets = self.parse_targets(self.target_var.get())
            if not targets:
                messagebox.showerror("Error", "Please enter valid targets!")
                return
        except ValueError as e:
            messagebox.showerror("Error", str(e))
            return

        dataset_type = self.dataset_type_var.get()
        if dataset_type == 'custom':
            custom_data = self.custom_data_var.get().strip()
            if not custom_data:
                messagebox.showerror("Error", "Please enter custom data!")
                return
            try:
                items = [item.strip() for item in custom_data.split(',') if item.strip()]
                self.dataset_manager.set_custom_dataset(items)
                self.update_dataset_info_display()
            except Exception as e:
                messagebox.showerror("Error", f"Invalid custom data: {e}")
                return

        mode = self.mode_var.get()
        if mode == 'realistic' and not QUANTUM_AVAILABLE:
            messagebox.showerror("Error", "Realistic mode requires Qiskit!")
            return

        self.is_running = True
        self.start_btn.configure(state='disabled')
        self.stop_btn.configure(state='normal')

        self.classical_text.delete(1.0, tk.END)
        self.quantum_text.delete(1.0, tk.END)
        self.results_text.delete(1.0, tk.END)

        thread = threading.Thread(target=self.run_unified_comparison,
                                  args=(targets, len(self.dataset_manager.current_dataset), mode))
        thread.daemon = True
        thread.start()

    def stop_comparison(self):
        self.is_running = False
        self.start_btn.configure(state='normal')
        self.stop_btn.configure(state='disabled')

    def reset_all(self):
        self.stop_comparison()
        self.classical_text.delete(1.0, tk.END)
        self.quantum_text.delete(1.0, tk.END)
        self.results_text.delete(1.0, tk.END)
        self.progress_var.set(0)
        self.current_classical_result = None
        self.current_quantum_result = None
        self.current_mode = None
        self.classical_steps = []

        if self.visual_window and self.visual_window.winfo_exists():
            for ax in [self.visual_ax1, self.visual_ax2]:
                ax.clear()
            self.visual_canvas.draw()

        self.display_mode_info()

    def update_results_font(self, *args):
        size = self.font_size_var.get()
        self.results_text.configure(font=('Consolas', size))

    def clear_results(self):
        self.results_text.delete(1.0, tk.END)

    def insert_formatted_text(self, text_widget, content, tag=None):
        start_idx = text_widget.index("end-1c")
        text_widget.insert(tk.END, content)
        if tag and hasattr(text_widget, 'tag_configure'):
            end_idx = text_widget.index("end-1c")
            text_widget.tag_add(tag, start_idx, end_idx)
        text_widget.see(tk.END)

    def display_mode_info(self):
        mode = self.mode_var.get()
        self.insert_formatted_text(self.results_text, f"\nMODE: {mode.upper()}\n", 'title')
        self.insert_formatted_text(self.results_text, "=" * 60 + "\n", 'header')

        if mode == 'realistic':
            self.insert_formatted_text(self.results_text, "REALISTIC MODE:\n", 'header')
            features = "  Quantum noise simulation\n  Gate error rates\n  Hardware limitations\n\n"
            self.insert_formatted_text(self.results_text, features)
        else:
            self.insert_formatted_text(self.results_text, "THEORETICAL MODE:\n", 'header')
            features = "  Perfect quantum gates\n  No noise or errors\n  Ideal conditions\n\n"
            self.insert_formatted_text(self.results_text, features)

    def open_results_window(self):
        results_window = tk.Toplevel(self.root)
        results_window.title("Detailed Results")
        results_window.geometry("800x600")
        results_window.configure(bg='#1a1a2e')

        results_text = scrolledtext.ScrolledText(results_window, bg='#0d1b2a', fg='white',
                                                 font=('Consolas', 12), wrap=tk.WORD)
        results_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        current_content = self.results_text.get(1.0, tk.END)
        results_text.insert(tk.END, current_content)

    def open_visual_analysis_window(self):
        if self.visual_window and self.visual_window.winfo_exists():
            self.visual_window.lift()
            return

        self.visual_window = tk.Toplevel(self.root)
        self.visual_window.title("Visual Analysis")
        self.visual_window.geometry("1000x700")
        self.visual_window.configure(bg='#1a1a2e')

        self.visual_fig, (self.visual_ax1, self.visual_ax2) = plt.subplots(2, 1, figsize=(12, 10),
                                                                           facecolor='#1a1a2e')
        self.visual_fig.patch.set_facecolor('#1a1a2e')
        self.visual_fig.subplots_adjust(hspace=0.4)

        for ax in [self.visual_ax1, self.visual_ax2]:
            ax.set_facecolor('#0f3460')
            ax.tick_params(colors='white', labelsize=9)
            ax.xaxis.label.set_color('white')
            ax.yaxis.label.set_color('white')
            ax.title.set_color('white')
            for spine in ax.spines.values():
                spine.set_color('white')

        self.visual_ax1.set_title('Classical Search Progress', color='white', fontweight='bold')
        self.visual_ax2.set_title('Quantum Results Analysis', color='white', fontweight='bold')

        visual_canvas_frame = ttk.Frame(self.visual_window)
        visual_canvas_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.visual_canvas = FigureCanvasTkAgg(self.visual_fig, visual_canvas_frame)
        self.visual_canvas.draw()
        self.visual_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        if (self.current_classical_result and self.current_quantum_result and self.current_mode):
            self.update_visual_analysis()

        def on_visual_close():
            self.visual_window.destroy()
            self.visual_window = None

        self.visual_window.protocol("WM_DELETE_WINDOW", on_visual_close)

    def update_visual_analysis(self):
        if not (self.visual_window and self.visual_window.winfo_exists()):
            return
        if not (self.current_classical_result and self.current_quantum_result):
            return

        self.visual_ax1.clear()
        self.visual_ax2.clear()

        # Plot 1: Classical search progress
        if self.classical_steps:
            steps_to_show = min(100, len(self.classical_steps))
            x_classical = range(1, steps_to_show + 1)
            y_classical = self.classical_steps[:steps_to_show]

            self.visual_ax1.plot(x_classical, y_classical, 'b-', linewidth=2, alpha=0.8, label='Search progress')
            self.visual_ax1.scatter(x_classical[::max(1, len(x_classical) // 10)],
                                    [y_classical[i] for i in
                                     range(0, len(y_classical), max(1, len(y_classical) // 10))],
                                    c='red', s=30, alpha=0.7, label='Sample points')

            self.visual_ax1.set_title('Classical Search Progress', color='white', fontweight='bold')
            self.visual_ax1.set_xlabel('Steps')
            self.visual_ax1.set_ylabel('Position Checked')
            self.visual_ax1.legend()
            self.visual_ax1.grid(True, alpha=0.3, color='white')

        # Plot 2: Quantum measurement results
        quantum_result = self.current_quantum_result
        if quantum_result.get('is_quantum', False) and 'measurement_counts' in quantum_result['quantum_result']:
            counts = quantum_result['quantum_result']['measurement_counts']
            total_shots = quantum_result['quantum_result']['total_shots']
            sorted_states = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:16]

            states = []
            probabilities = []
            colors = []

            for state_binary, count in sorted_states:
                state_decimal = int(state_binary, 2)
                prob = count / total_shots
                states.append(f"{state_decimal}")
                probabilities.append(prob)
                target_indices = quantum_result['quantum_result'].get('target_indices', quantum_result['found_indices'])
                colors.append('red' if state_decimal in target_indices else 'blue')

            self.visual_ax2.bar(range(len(states)), probabilities, color=colors, alpha=0.7)
            self.visual_ax2.set_title(f'Quantum Measurement Results ({self.current_mode.title()} Mode)',
                                      color='white', fontweight='bold')
            self.visual_ax2.set_xlabel('Quantum States')
            self.visual_ax2.set_ylabel('Measurement Probability')
            self.visual_ax2.set_xticks(range(len(states)))
            self.visual_ax2.set_xticklabels(states, rotation=45)

            success_rate = quantum_result['success_rate']
            self.visual_ax2.text(0.7, 0.9, f'Success: {success_rate:.1%}',
                                 transform=self.visual_ax2.transAxes,
                                 bbox=dict(boxstyle='round', facecolor='green', alpha=0.7),
                                 fontsize=10, color='white', fontweight='bold')

            if self.current_mode == 'realistic' and 'noise_degradation' in quantum_result['quantum_result']:
                noise_factor = quantum_result['quantum_result']['noise_degradation']
                self.visual_ax2.text(0.7, 0.8, f'Noise: {noise_factor:.2f}',
                                     transform=self.visual_ax2.transAxes,
                                     bbox=dict(boxstyle='round', facecolor='orange', alpha=0.7),
                                     fontsize=9, color='white')
        else:
            categories = ['Steps', 'Time (ms)', 'Success (%)']
            classical_values = [self.current_classical_result['steps'],
                                self.current_classical_result['time'] * 1000,
                                self.current_classical_result['efficiency']]
            quantum_values = [quantum_result['steps'],
                              quantum_result['time'] * 1000,
                              quantum_result['success_rate'] * 100]

            x = np.arange(len(categories))
            width = 0.35
            self.visual_ax2.bar(x - width / 2, classical_values, width, label='Classical', alpha=0.8, color='blue')
            self.visual_ax2.bar(x + width / 2, quantum_values, width, label='Quantum', alpha=0.8, color='red')
            self.visual_ax2.set_title(f'Performance Comparison', color='white', fontweight='bold')
            self.visual_ax2.set_xlabel('Metrics')
            self.visual_ax2.set_ylabel('Values')
            self.visual_ax2.set_xticks(x)
            self.visual_ax2.set_xticklabels(categories)
            self.visual_ax2.legend()
            self.visual_ax2.grid(True, alpha=0.3, color='white')

        for ax in [self.visual_ax1, self.visual_ax2]:
            ax.set_facecolor('#0f3460')
            ax.tick_params(colors='white', labelsize=9)
            ax.xaxis.label.set_color('white')
            ax.yaxis.label.set_color('white')
            ax.title.set_color('white')
            for spine in ax.spines.values():
                spine.set_color('white')

        self.visual_fig.tight_layout()
        self.visual_canvas.draw()

    def run_unified_comparison(self, targets, size, mode):
        """Điều phối comparison - gọi thuật toán và hiển thị riêng biệt"""
        try:
            # Display header
            self.root.after(0, self.display_comparison_start, targets, size, mode)

            # Chuẩn bị target indices
            target_indices = []
            for target in targets:
                idx = self.dataset_manager.find_item_index(target)
                if idx is not None:
                    target_indices.append(idx)

            # === CLASSICAL SEARCH ===
            if self.is_running:
                # ⏱️ Chạy thuật toán - CHỈ TÍNH THỜI GIAN NÀY
                classical_result = self.run_classical_search(targets, self.dataset_manager.current_dataset)

                # 🎨 Hiển thị sau - KHÔNG tính vào thời gian
                self.root.after(0, self.display_classical_output, classical_result, targets)

                # Update progress (50%)
                self.root.after(0, lambda: self.progress_var.set(50))

            # === QUANTUM SEARCH ===
            if self.is_running:
                # ⏱️ Chạy thuật toán - CHỈ TÍNH THỜI GIAN NÀY
                quantum_result = self.run_quantum_search(target_indices, size, mode)

                # 🎨 Hiển thị sau - KHÔNG tính vào thời gian
                self.root.after(0, self.display_quantum_output, quantum_result)

                # Update progress (75%)
                self.root.after(0, lambda: self.progress_var.set(75))

            # Lưu kết quả để visualize
            self.current_classical_result = classical_result
            self.current_quantum_result = quantum_result
            self.current_mode = mode

            # === FINAL COMPARISON ===
            if self.is_running:
                self.root.after(0, self.display_final_comparison,
                                classical_result, quantum_result, targets, size, mode)

                # Update progress (100%)
                self.root.after(0, lambda: self.progress_var.set(100))

        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
        finally:
            self.root.after(0, self.stop_comparison)

    def display_comparison_start(self, targets, size, mode):
        targets_str = ', '.join(map(str, targets))
        n_qubits = int(np.ceil(np.log2(size))) if size > 1 else 1

        self.insert_formatted_text(self.results_text, f"\nQUANTUM SEARCH COMPARISON\n", 'title')
        self.insert_formatted_text(self.results_text, "=" * 70 + "\n", 'header')

        info = f"""Targets: {targets_str[:100]} ({len(targets)} values)
Dataset: {size:,} items - {self.dataset_manager.dataset_type}
Mode: {mode.upper()}
Qubits: {n_qubits}

"""
        self.insert_formatted_text(self.results_text, info)

    def run_classical_search(self, targets, dataset):

        # ✅ BẮT ĐẦU ĐO THỜI GIAN
        start_time = time.time()

        # Khởi tạo biến
        steps = 0
        found_targets = []
        found_positions = {}
        targets_set = set(map(str, targets))
        remaining_targets = targets_set.copy()

        # Lưu lịch sử tìm kiếm (để visualize sau)
        self.classical_steps = []

        # THUẬT TOÁN CLASSICAL SEARCH
        for i, item in enumerate(dataset):
            if not self.is_running:
                break

            steps += 1
            current_value = item
            self.classical_steps.append(i)

            # Kiểm tra target
            is_target = str(current_value) in remaining_targets

            if is_target:
                found_targets.append(current_value)
                found_positions[current_value] = i
                remaining_targets.remove(str(current_value))

            # Early termination
            if not remaining_targets:
                break

        # ✅ KẾT THÚC ĐO THỜI GIAN
        end_time = time.time()

        # Tạo kết quả
        result = {
            'algorithm': 'Classical Linear Search',
            'found_count': len(found_targets),
            'total_targets': len(targets),
            'found_targets': found_targets,
            'found_positions': found_positions,
            'steps': steps,
            'time': end_time - start_time,  # ⏱️ THỜI GIAN THUẦN THUẬT TOÁN
            'complexity': 'O(N)',
            'efficiency': (len(found_targets) / len(targets)) * 100 if targets else 0,
            'dataset_type': self.dataset_manager.dataset_type,
            'dataset_size': len(dataset)
        }

        return result

    def display_classical_output(self, classical_result, targets):
        """Hiển thị kết quả classical search"""

        dataset = self.dataset_manager.current_dataset

        # Header
        self.classical_text.insert(tk.END, "🔍 CLASSICAL LINEAR SEARCH\n")
        self.classical_text.insert(tk.END, "=" * 40 + "\n")
        self.classical_text.insert(tk.END, f"Dataset Type: {classical_result['dataset_type']}\n")
        self.classical_text.insert(tk.END, f"Dataset Size: {classical_result['dataset_size']:,} items\n")
        self.classical_text.insert(tk.END, f"Searching for: {', '.join(map(str, targets))}\n\n")

        # Hiển thị một số bước quan trọng (từ lịch sử đã lưu)
        steps = classical_result['steps']
        found_positions = classical_result['found_positions']

        # Hiển thị các bước đầu
        self.classical_text.insert(tk.END, "📝 Search Progress (selected steps):\n")

        steps_to_show = min(10, len(self.classical_steps))
        for idx in range(steps_to_show):
            pos = self.classical_steps[idx]
            value = dataset[pos] if pos < len(dataset) else "N/A"
            self.classical_text.insert(tk.END,
                                       f"Step {idx + 1:>4}: Position {pos:>4} → value = {str(value)[:10]:>10}\n")

        if len(self.classical_steps) > 10:
            self.classical_text.insert(tk.END, f"... (skipped {len(self.classical_steps) - 10} steps)\n")

        # Hiển thị các targets được tìm thấy
        self.classical_text.insert(tk.END, f"\n✅ FOUND TARGETS:\n")
        for target, pos in found_positions.items():
            self.classical_text.insert(tk.END, f"   • Target '{target}' found at position {pos}\n")

        if classical_result['found_count'] < classical_result['total_targets']:
            not_found = classical_result['total_targets'] - classical_result['found_count']
            self.classical_text.insert(tk.END, f"\n❌ {not_found} target(s) not found\n")

        # Summary
        summary = f"""
    {'=' * 40}
    📊 CLASSICAL RESULTS:
       • Found: {classical_result['found_count']}/{classical_result['total_targets']} targets ({classical_result['efficiency']:.1f}%)
       • Steps taken: {classical_result['steps']:,}
       • Time: {classical_result['time']:.6f} seconds
       • Complexity: O(N)
       • Dataset Type: {classical_result['dataset_type']}
    """
        self.classical_text.insert(tk.END, summary)
        self.classical_text.see(tk.END)

    def run_quantum_search(self, target_indices, size, mode):
        """Quantum search - đo thời gian"""

        n_qubits = int(np.ceil(np.log2(size))) if size > 1 else 1


        start_time = time.time()

        # Tạo và chạy quantum engine
        quantum_engine = QuantumGroverEngine(n_qubits, target_indices, mode, self.dataset_manager)
        quantum_result = quantum_engine.run_quantum_search(shots=4096)

        end_time = time.time()

        # Map indices về actual values
        found_values = []
        for idx in quantum_result.get('found_targets', []):
            if 0 <= idx < len(self.dataset_manager.current_dataset):
                found_values.append(self.dataset_manager.current_dataset[idx])


        result = {
            'algorithm': f'Quantum Grover ({mode})',
            'found_count': len(found_values),
            'total_targets': len(target_indices),
            'found_targets': found_values,
            'found_values': found_values,
            'found_indices': quantum_result.get('found_targets', []),
            'target_indices': target_indices,
            'steps': quantum_result['iterations'],
            'time': end_time - start_time,
            'complexity': 'O(√N)',
            'success_rate': quantum_result['success_rate'],
            'mode': mode,
            'is_quantum': quantum_result.get('is_quantum', False),
            'quantum_result': quantum_result,
            'n_qubits': n_qubits,
            'size': size
        }

        return result

    def display_quantum_output(self, quantum_result):
        """Hiển thị kết quả quantum search"""

        mode = quantum_result['mode']
        n_qubits = quantum_result['n_qubits']
        size = quantum_result['size']
        target_indices = quantum_result['target_indices']
        found_values = quantum_result['found_targets']
        qr = quantum_result['quantum_result']

        # Header
        mode_text = f"⚡ QUANTUM GROVER - {mode.upper()} MODE"
        self.quantum_text.insert(tk.END, f"{mode_text}\n")
        self.quantum_text.insert(tk.END, "=" * 50 + "\n")
        self.quantum_text.insert(tk.END, f"Dataset Type: {self.dataset_manager.dataset_type}\n")
        self.quantum_text.insert(tk.END, f"Search space: {size} items → {2 ** n_qubits} quantum states\n")
        self.quantum_text.insert(tk.END, f"Qubits required: {n_qubits}\n")
        self.quantum_text.insert(tk.END, f"Target indices: {target_indices}\n")
        self.quantum_text.insert(tk.END, f"Number of targets: {len(target_indices)}\n")
        self.quantum_text.insert(tk.END, f"Mode: {mode}\n\n")

        # ✅ CHỈ HIỂN THỊ GROVER TRACE CHO THEORETICAL MODE
        if 'grover_trace' in qr and mode == 'theoretical':
            self.quantum_text.insert(tk.END, "🔄 GROVER ITERATION TRACE (THEORETICAL):\n")
            self.quantum_text.insert(tk.END, "=" * 75 + "\n\n")

            grover_trace = qr['grover_trace']

            for step in grover_trace:
                iteration = step['iteration']
                phase = step['phase']
                description = step['description']
                target_prob = step['target_probability']

                # Header cho mỗi bước
                if 'Initialization' in phase:
                    self.quantum_text.insert(tk.END, f"┌─ STEP 0: {phase}\n")
                elif 'Oracle' in phase:
                    self.quantum_text.insert(tk.END, f"├─ STEP {iteration}a: {phase}\n")
                else:  # Diffusion
                    self.quantum_text.insert(tk.END, f"└─ STEP {iteration}b: {phase}\n")

                self.quantum_text.insert(tk.END, f"│  Operation: {description}\n")

                # Target amplitude
                if 'target_amplitude' in step:
                    target_amp = step['target_amplitude']
                    self.quantum_text.insert(tk.END,
                                             f"│  ┌─ Target States Amplitude (each): {target_amp:>8.5f}  ")

                    bar_length = 20
                    filled = int(abs(target_amp) * bar_length)
                    sign = "+" if target_amp >= 0 else "-"
                    bar = "█" * filled + "░" * (bar_length - filled)
                    self.quantum_text.insert(tk.END, f"[{sign}{bar}]\n")

                # Non-target amplitude
                if 'non_target_amplitude' in step:
                    non_target_amp = step['non_target_amplitude']
                    self.quantum_text.insert(tk.END,
                                             f"│  └─ Non-Target States Amplitude (each): {non_target_amp:>8.5f}  ")

                    bar_length = 20
                    filled = int(abs(non_target_amp) * bar_length)
                    sign = "+" if non_target_amp >= 0 else "-"
                    bar = "█" * filled + "░" * (bar_length - filled)
                    self.quantum_text.insert(tk.END, f"[{sign}{bar}]\n")

                # Probabilities
                num_targets = len(target_indices)
                num_non_targets = size - num_targets

                target_prob_clamped = max(0.0, min(1.0, target_prob))
                non_target_prob = 1.0 - target_prob_clamped

                self.quantum_text.insert(tk.END, f"│  Probabilities:\n")
                self.quantum_text.insert(tk.END,
                                         f"│    • ALL {num_targets} Target(s):     {target_prob_clamped:>7.2%}  ")

                prob_bar_length = 25
                prob_filled = int(target_prob_clamped * prob_bar_length)
                prob_bar = "█" * prob_filled + "░" * (prob_bar_length - prob_filled)
                self.quantum_text.insert(tk.END, f"[{prob_bar}]\n")

                if num_targets > 0:
                    prob_per_target = target_prob_clamped / num_targets
                    self.quantum_text.insert(tk.END,
                                             f"│    • Each Target State:   {prob_per_target:>7.2%}\n")

                self.quantum_text.insert(tk.END,
                                         f"│    • ALL {num_non_targets} Non-Target(s): {non_target_prob:>7.2%}  ")

                non_prob_filled = int(non_target_prob * prob_bar_length)
                non_prob_bar = "█" * non_prob_filled + "░" * (prob_bar_length - non_prob_filled)
                self.quantum_text.insert(tk.END, f"[{non_prob_bar}]\n")

                if 'amplification' in step:
                    amp_factor = step['amplification']
                    self.quantum_text.insert(tk.END,
                                             f"│  Amplification: {amp_factor:>6.2f}× from initial\n")

                self.quantum_text.insert(tk.END, "│\n")

        # ✅ THÔNG BÁO CHO REALISTIC MODE
        elif mode == 'realistic':
            self.quantum_text.insert(tk.END, "ℹ️ REALISTIC MODE NOTE:\n")
            self.quantum_text.insert(tk.END, "─" * 75 + "\n")
            self.quantum_text.insert(tk.END,
                                     "In realistic mode with quantum noise, the actual measurement results\n")
            self.quantum_text.insert(tk.END,
                                     "differ significantly from theoretical predictions. The iteration trace\n")
            self.quantum_text.insert(tk.END,
                                     "is hidden to avoid confusion. See measurement results below for actual\n")
            self.quantum_text.insert(tk.END,
                                     "quantum hardware behavior with noise and decoherence.\n\n")

        # Quantum Execution Details
        if quantum_result['is_quantum']:
            self.quantum_text.insert(tk.END, f"⚡ QUANTUM EXECUTION:\n")

            if mode == 'realistic':
                self.quantum_text.insert(tk.END, f"   • Circuit depth: {qr.get('circuit_depth', 'N/A')}\n")

                gate_count = qr.get('gate_count', {})
                gate_str = ', '.join([f"{k}={v}" for k, v in list(gate_count.items())[:5]])
                self.quantum_text.insert(tk.END, f"   • Gate count: {gate_str}\n")

                self.quantum_text.insert(tk.END, f"   • Quantum time: {qr.get('quantum_time', 0):.6f}s\n")

                # Noise analysis
                if 'noise_degradation' in qr:
                    theoretical_rate = qr.get('theoretical_success_rate', 0)
                    actual_rate = qr['success_rate']
                    degradation = qr['noise_degradation']

                    self.quantum_text.insert(tk.END, f"\n📊 NOISE ANALYSIS:\n")
                    self.quantum_text.insert(tk.END, f"   • Theoretical success: {theoretical_rate:.1%}\n")
                    self.quantum_text.insert(tk.END, f"   • Actual success: {actual_rate:.1%}\n")
                    self.quantum_text.insert(tk.END, f"   • Noise degradation factor: {degradation:.2f}\n")

                    # ✅ SỬA: Phân tích chi tiết hơn
                    if degradation < 0.5:
                        self.quantum_text.insert(tk.END,
                                                 f"   ❌ SEVERE noise impact - {(1 - degradation) * 100:.0f}% loss!\n")
                        self.quantum_text.insert(tk.END, f"      → Circuit too deep or noise too high\n")
                    elif degradation < 0.8:
                        self.quantum_text.insert(tk.END,
                                                 f"   ⚠️ Significant noise impact - {(1 - degradation) * 100:.0f}% loss\n")
                        self.quantum_text.insert(tk.END, f"      → Consider error correction\n")
                    else:
                        self.quantum_text.insert(tk.END,
                                                 f"   ✅ Acceptable noise level - {(1 - degradation) * 100:.0f}% loss\n")

            self.quantum_text.insert(tk.END, f"\n   • Total shots: {qr['total_shots']}\n")
            self.quantum_text.insert(tk.END, f"   • Success rate: {qr['success_rate']:.1%}\n")
            self.quantum_text.insert(tk.END, f"   • Found values: {found_values}\n")

            # Measurement results table - ✅ QUAN TRỌNG NHẤT CHO REALISTIC MODE
            if 'measurement_counts' in qr:
                self.quantum_text.insert(tk.END, f"\n📈 ACTUAL MEASUREMENT RESULTS ")
                if mode == 'realistic':
                    self.quantum_text.insert(tk.END, "(WITH NOISE):\n")
                else:
                    self.quantum_text.insert(tk.END, "(THEORETICAL):\n")

                counts = qr['measurement_counts']
                sorted_states = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:10]

                self.quantum_text.insert(tk.END,
                                         "   State    | Decimal | Target Value    | Count | Prob   | Mark\n")
                self.quantum_text.insert(tk.END,
                                         "   ---------|---------|-----------------|-------|--------|------\n")

                for state_binary, count in sorted_states:
                    state_decimal = int(state_binary, 2)
                    prob = count / qr['total_shots']
                    is_target = "🎯" if state_decimal in target_indices else "  "

                    if state_decimal < len(self.dataset_manager.current_dataset):
                        actual_value = str(self.dataset_manager.current_dataset[state_decimal])
                        if len(actual_value) > 15:
                            actual_value = actual_value[:12] + "..."
                    else:
                        actual_value = "N/A"

                    self.quantum_text.insert(tk.END,
                                             f"   {state_binary} | {state_decimal:>7} | {actual_value:>15} | "
                                             f"{count:>5} | {prob:>6.1%} | {is_target}\n")

        else:
            # Theoretical fallback
            self.quantum_text.insert(tk.END, f"📊 THEORETICAL CALCULATION:\n")
            theoretical_success = qr.get('success_rate', 0)
            self.quantum_text.insert(tk.END, f"   • Theoretical success rate: {theoretical_success:.1%}\n")
            self.quantum_text.insert(tk.END, f"   • Expected targets: {found_values}\n")

        # Summary
        summary = f"""
    {'=' * 50}
    📊 QUANTUM RESULTS ({mode.upper()}):
       • Success rate: {qr['success_rate']:.1%}
       • Found values: {found_values}
       • Quantum iterations: {qr['iterations']}
       • Total time: {quantum_result['time']:.6f}s
       • Complexity: O(√N)
       • Dataset: {self.dataset_manager.dataset_type}
    """
        self.quantum_text.insert(tk.END, summary)
        self.quantum_text.see(tk.END)

    def display_final_comparison(self, classical_result, quantum_result, targets, size, mode):
        actual_speedup = classical_result['steps'] / quantum_result['steps'] if quantum_result['steps'] > 0 else 0
        time_speedup = classical_result['time'] / quantum_result['time'] if quantum_result['time'] > 0 else 0
        theoretical_speedup = np.sqrt(size / len(targets)) if len(targets) > 0 else 1

        targets_str = ', '.join(map(str, targets))

        # ENHANCED HEADER
        self.insert_formatted_text(self.results_text,
                                   f"\n\n🏆 FINAL COMPARISON - {mode.upper()} MODE\n", 'title')
        self.insert_formatted_text(self.results_text, "=" * 70 + "\n", 'header')

        basic_info = f"""🎯 Targets: {targets_str[:100]} ({len(targets)} values)
    📊 Dataset: {size:,} items - {self.dataset_manager.dataset_type}
    🔬 Mode: {mode.upper()}

    """
        self.insert_formatted_text(self.results_text, basic_info)

        # DETAILED COMPARISON TABLE
        self.insert_formatted_text(self.results_text, "📋 PERFORMANCE COMPARISON:\n", 'header')

        table_header = """    ┌─────────────────────────┬─────────────────┬─────────────────┐
    │ METRIC                  │ CLASSICAL       │ QUANTUM         │
    ├─────────────────────────┼─────────────────┼─────────────────┤"""

        table_rows = f"""    │ Steps/Iterations        │ {classical_result['steps']:>15,} │ {quantum_result['steps']:>15} │
    │ Wall Clock Time         │ {classical_result['time']:>14.4f}s │ {quantum_result['time']:>14.4f}s │
    │ Success Rate            │ {classical_result['efficiency']:>14.1f}% │ {quantum_result['success_rate'] * 100:>14.1f}% │
    │ Found Targets           │ {classical_result['found_count']:>15} │ {quantum_result['found_count']:>15} │
    │ Algorithmic Complexity  │ {'O(N)':>15} │ {'O(√N)':>15} │
    │ Implementation Mode     │ {'Deterministic':>15} │ {mode.title():>15} │"""

        table_footer = "    └─────────────────────────┴─────────────────┴─────────────────┘"

        self.insert_formatted_text(self.results_text, table_header + "\n")
        self.insert_formatted_text(self.results_text, table_rows + "\n")
        self.insert_formatted_text(self.results_text, table_footer + "\n\n")



        # MODE-SPECIFIC ANALYSIS
        self.insert_formatted_text(self.results_text, "🔬 MODE-SPECIFIC ANALYSIS:\n", 'header')

        if mode == 'realistic':
            qr = quantum_result['quantum_result']
            if 'noise_degradation' in qr:
                noise_factor = qr['noise_degradation']
                if noise_factor < 0.5:
                    self.insert_formatted_text(self.results_text,
                                               "   ❌ QUANTUM DISADVANTAGE: Noise severely degraded performance\n",
                                               'error')
                    degradation_info = f"""   • Noise degradation factor: {noise_factor:.2f}
       • Error rates too high for practical advantage
       • Circuit depth exceeded noise tolerance

    """
                elif noise_factor < 0.8:
                    self.insert_formatted_text(self.results_text,
                                               "   ⚠️ LIMITED QUANTUM ADVANTAGE: Significant noise impact\n", 'warning')
                    degradation_info = f"""   • Noise degradation factor: {noise_factor:.2f}
       • Performance reduced but still beneficial

    """
                else:
                    self.insert_formatted_text(self.results_text,
                                               "   ✅ QUANTUM ADVANTAGE MAINTAINED: Low noise impact\n", 'success')
                    degradation_info = f"""   • Noise degradation factor: {noise_factor:.2f}
       • Error rates within acceptable limits

    """
                self.insert_formatted_text(self.results_text, degradation_info)

            implications = f"""📈 REALISTIC IMPLICATIONS:
       • Circuit depth: {qr.get('circuit_depth', 'N/A')}
       • Practical quantum computing constraints demonstrated

    """
            self.insert_formatted_text(self.results_text, implications)

        else:  # theoretical mode
            self.insert_formatted_text(self.results_text,
                                       "   ✨ THEORETICAL PERFECT PERFORMANCE:\n", 'success')
            perfect_info = """   • No quantum noise or errors
       • Ideal gate fidelity
       • Perfect amplitude amplification

    """
            self.insert_formatted_text(self.results_text, perfect_info)

        # CONCLUSION
        self.insert_formatted_text(self.results_text, "💡 CONCLUSION:\n", 'header')
        conclusion = f"""   Quantum search with {len(targets)} targets in {size:,} items
       Dataset type: {self.dataset_manager.dataset_type}

       {'🚨 Real quantum computers face significant challenges' if mode == 'realistic' else '🌟 Perfect quantum computers provide substantial advantages'}.

    ⏱️ Completed: {time.strftime('%H:%M:%S')}
    """
        self.insert_formatted_text(self.results_text, conclusion)

        # Update visualization
        if self.visual_window and self.visual_window.winfo_exists():
            self.update_visual_analysis()

        self.progress_var.set(100)

def main():
    missing_deps = []
    try:
        import tkinter
        import numpy
        import matplotlib
    except ImportError as e:
        missing_deps.append(str(e))

    if missing_deps:
        print(f"Missing dependencies: {missing_deps}")
        print("Install with: pip install numpy matplotlib")
        return

    root = tk.Tk()
    try:
        root.option_add('*Font', 'Arial 9')
    except:
        pass

    app = UnifiedQuantumSearchApp(root)

    def on_closing():
        app.stop_comparison()
        root.destroy()
        root.quit()

    root.protocol("WM_DELETE_WINDOW", on_closing)

    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2) + 50
    root.geometry(f'+{x}+{y}')

    print(f"\nLaunching application...")
    root.mainloop()


if __name__ == "__main__":
    main()