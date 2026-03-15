import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
import threading
import os
import subprocess
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

from src.domain.models import MediaFile, DuplicateGroup
from src.application.use_cases import ScanMediaUseCase, OrganizeMediaUseCase
from src.infrastructure.file_system import LocalFileSystemService
from src.infrastructure.hashing import MD5HashingStrategy, PHashHashingStrategy
from src.infrastructure.logger import FileLoggerService

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Duplicate Image Finder (Clean V2)")
        self.geometry("1000x800")

        # Core logic setup
        self.file_system = LocalFileSystemService()
        self.logger = FileLoggerService(Path("logs"))
        
        self.scan_paths: List[Path] = []
        self.duplicates: List[DuplicateGroup] = []
        self.is_scanning = False
        self.stop_requested = False
        
        # Selection management: {hash: {path: BooleanVar}}
        self.selection_vars: Dict[str, Dict[Path, tk.BooleanVar]] = {}

        self.setup_ui()

    def setup_ui(self):
        # Use PanedWindow for manual resizing of sidebar
        self.paned_window = tk.PanedWindow(self, orient=tk.HORIZONTAL, sashwidth=4, bg="#1a1a1a", borderwidth=0)
        self.paned_window.pack(fill="both", expand=True)

        # Sidebar Pane
        self.sidebar = ctk.CTkFrame(self.paned_window, corner_radius=0)
        self.paned_window.add(self.sidebar, width=250, minsize=150)
        
        self.sidebar.grid_columnconfigure(0, weight=1)
        self.sidebar.grid_rowconfigure(3, weight=1)

        self.logo_label = ctk.CTkLabel(self.sidebar, text="Scan Folders", font=ctk.CTkFont(size=20, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(20, 10))

        self.add_folder_btn = ctk.CTkButton(self.sidebar, text="Add Folder", command=self.add_folder)
        self.add_folder_btn.grid(row=1, column=0, padx=20, pady=10)

        self.remove_folder_btn = ctk.CTkButton(self.sidebar, text="Remove Selected", command=self.remove_folder)
        self.remove_folder_btn.grid(row=2, column=0, padx=20, pady=10)

        self.path_listbox = tk.Listbox(self.sidebar, bg="#333333", fg="white", 
                                       selectbackground="#1f538d", borderwidth=0, 
                                       highlightthickness=0, font=("Segoe UI", 9))
        self.path_listbox.grid(row=3, column=0, padx=20, pady=10, sticky="nsew")

        self.appearance_mode_optionemenu = ctk.CTkOptionMenu(self.sidebar, values=["Light", "Dark", "System"], command=ctk.set_appearance_mode)
        self.appearance_mode_optionemenu.grid(row=5, column=0, padx=20, pady=(10, 20))
        self.appearance_mode_optionemenu.set("System")

        # Main Content Pane
        self.main_frame = ctk.CTkFrame(self.paned_window, corner_radius=0)
        self.paned_window.add(self.main_frame)
        self.main_frame.grid_columnconfigure(0, weight=1)
        self.main_frame.grid_rowconfigure(2, weight=1)

        # Control Panel
        self.control_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.control_frame.grid(row=0, column=0, padx=20, pady=10, sticky="ew")
        
        self.perceptual_var = tk.BooleanVar(value=False)
        self.perceptual_switch = ctk.CTkSwitch(self.control_frame, text="Similar Image Detection (pHash)", variable=self.perceptual_var)
        self.perceptual_switch.pack(side="left", padx=10)

        self.start_btn = ctk.CTkButton(self.control_frame, text="Start Scan", command=self.handle_scan_btn)
        self.start_btn.pack(side="right", padx=10)

        # Result Area
        self.result_label = ctk.CTkLabel(self.main_frame, text="Scan Results (Check to KEEP, Uncheck to ORGANIZE)", font=ctk.CTkFont(size=14, weight="bold"))
        self.result_label.grid(row=1, column=0, padx=20, pady=(10, 0), sticky="w")

        self.result_container = ctk.CTkScrollableFrame(self.main_frame, fg_color="#2b2b2b", corner_radius=0)
        self.result_container.grid(row=2, column=0, padx=20, pady=10, sticky="nsew")
        self.result_container.grid_columnconfigure(0, weight=1)

        # Progress Area
        self.progress_bar = ctk.CTkProgressBar(self.main_frame)
        self.progress_bar.grid(row=3, column=0, padx=20, pady=10, sticky="ew")
        self.progress_bar.set(0)

        self.status_label = ctk.CTkLabel(self.main_frame, text="Ready")
        self.status_label.grid(row=4, column=0, padx=20, pady=(0, 10), sticky="w")

        # Action Buttons
        self.action_frame = ctk.CTkFrame(self.main_frame, fg_color="transparent")
        self.action_frame.grid(row=5, column=0, padx=20, pady=10, sticky="ew")

        self.move_btn = ctk.CTkButton(self.action_frame, text="Move UNCHECKED Files", command=self.move_duplicates, state="disabled")
        self.move_btn.pack(side="left", padx=10)

        self.delete_btn = ctk.CTkButton(self.action_frame, text="Delete UNCHECKED Files", command=self.delete_duplicates, state="disabled", fg_color="red", hover_color="#990000")
        self.delete_btn.pack(side="left", padx=10)

    def add_folder(self):
        folder = filedialog.askdirectory()
        if folder:
            p = Path(folder)
            if p not in self.scan_paths:
                self.scan_paths.append(p)
                self.path_listbox.insert(tk.END, str(p))

    def remove_folder(self):
        selection = self.path_listbox.curselection()
        if selection:
            idx = selection[0]
            self.scan_paths.pop(idx)
            self.path_listbox.delete(idx)

    def handle_scan_btn(self):
        if self.is_scanning:
            self.stop_requested = True
            self.update_status("Stopping scan...")
        else:
            self.start_scan()

    def start_scan(self):
        if not self.scan_paths:
            messagebox.showwarning("Warning", "Please add at least one folder to scan.")
            return
        
        self.is_scanning = True
        self.stop_requested = False
        self.start_btn.configure(text="Stop Scan", fg_color="#cc3300", hover_color="#992600")
        self.move_btn.configure(state="disabled")
        self.delete_btn.configure(state="disabled")
        self.clear_results()
        
        thread = threading.Thread(target=self.scan_worker)
        thread.daemon = True
        thread.start()

    def scan_worker(self):
        # Choose strategy
        hashing_strategy = PHashHashingStrategy() if self.perceptual_var.get() else MD5HashingStrategy()
        scanner = ScanMediaUseCase(self.file_system, hashing_strategy, self.logger)
        
        def callback(status: str, progress: float = 0.0):
            if self.stop_requested:
                raise Exception("Scan stopped by user")
            self.after(0, lambda: self.status_label.configure(text=status))
            self.after(0, lambda: self.progress_bar.set(progress))

        try:
            self.duplicates = scanner.execute(self.scan_paths, callback)
            self.after(0, self.finish_scan)
            self.generate_scan_log()
        except Exception as e:
            if "Scan stopped by user" in str(e):
                self.after(0, self.reset_scan_ui)
            else:
                self.after(0, lambda: messagebox.showerror("Error", f"An error occurred: {e}"))
                self.after(0, self.reset_scan_ui)

    def finish_scan(self):
        self.is_scanning = False
        self.start_btn.configure(text="Start Scan", fg_color=ctk.ThemeManager.theme["CTkButton"]["fg_color"], 
                                 hover_color=ctk.ThemeManager.theme["CTkButton"]["hover_color"])
        
        if not self.duplicates:
            self.update_status("Scan complete. No duplicates found.")
            return

        self.update_status(f"Scan complete. Found {len(self.duplicates)} duplicate sets.")
        self.move_btn.configure(state="normal")
        self.delete_btn.configure(state="normal")
        self.display_results()

    def reset_scan_ui(self):
        self.is_scanning = False
        self.stop_requested = False
        self.start_btn.configure(text="Start Scan", fg_color=ctk.ThemeManager.theme["CTkButton"]["fg_color"], 
                                 hover_color=ctk.ThemeManager.theme["CTkButton"]["hover_color"])
        self.progress_bar.set(0)
        self.update_status("Scan cancelled.")
        self.clear_results()
        self.duplicates = []

    def clear_results(self):
        for widget in self.result_container.winfo_children():
            widget.destroy()
        self.selection_vars = {}

    def display_results(self):
        self.clear_results()
        for group in self.duplicates:
            group_frame = ctk.CTkFrame(self.result_container, fg_color="#333333", corner_radius=5)
            group_frame.pack(fill="x", padx=5, pady=5)
            group_frame.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(group_frame, text=f"Hash: {group.hash_value[:16]}", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=0, padx=10, pady=5, sticky="w")
            
            self.selection_vars[group.hash_value] = {}
            for i, file in enumerate(group.files):
                row_frame = ctk.CTkFrame(group_frame, fg_color="transparent")
                row_frame.grid(row=i+1, column=0, columnspan=2, sticky="ew", padx=10, pady=2)
                row_frame.grid_columnconfigure(1, weight=1)

                var = tk.BooleanVar(value=(i == 0))
                self.selection_vars[group.hash_value][file.path] = var
                
                cb = ctk.CTkCheckBox(row_frame, text="", variable=var, width=20)
                cb.grid(row=0, column=0, padx=(0, 5))

                path_label = ctk.CTkLabel(row_frame, text=str(file.path), anchor="w", cursor="hand2", font=ctk.CTkFont(size=11))
                path_label.grid(row=0, column=1, sticky="w")
                path_label.bind("<Button-1>", lambda e, path=file.path: self.open_file(path))

                view_btn = ctk.CTkButton(row_frame, text="View", width=50, height=20, font=ctk.CTkFont(size=10),
                                        command=lambda path=file.path: self.open_file(path))
                view_btn.grid(row=0, column=2, padx=5)

    def open_file(self, path: Path):
        try:
            if os.name == 'nt': os.startfile(str(path))
            else: subprocess.run(['open' if sys.platform == 'darwin' else 'xdg-open', str(path)])
        except Exception as e: messagebox.showerror("Error", f"Could not open file: {e}")

    def update_status(self, text):
        self.after(0, lambda: self.status_label.configure(text=text))

    def validate_selection(self) -> bool:
        invalid_groups = []
        for group in self.duplicates:
            checked = sum(1 for f in group.files if self.selection_vars[group.hash_value][f.path].get())
            if checked == 0: invalid_groups.append(group.hash_value[:8])
        
        if invalid_groups:
            messagebox.showerror("Selection Error", f"Group(s) {', '.join(invalid_groups)} must have at least ONE file checked.")
            return False
        return True

    def get_organized_groups(self) -> List[DuplicateGroup]:
        """Return a new list of groups containing only the files to be moved/deleted."""
        to_organize = []
        for group in self.duplicates:
            files_to_remove = [f for f in group.files if not self.selection_vars[group.hash_value][f.path].get()]
            if files_to_remove:
                # We create a pseudo-group for OrganizeMediaUseCase
                # Organizer expects group.duplicates which is group.files[1:]
                # So we put a dummy at index 0
                to_organize.append(DuplicateGroup(group.hash_value, [None] + files_to_remove))
        return to_organize

    def generate_scan_log(self):
        total_removable = sum(len(g.files) - 1 for g in self.duplicates)
        log = [f"[SCAN] {datetime.now()}\nMode: {'Similar' if self.perceptual_var.get() else 'Exact'}\nGroups: {len(self.duplicates)}\nFiles: {total_removable}\n"]
        for g in self.duplicates:
            log.append(f"Hash: {g.hash_value}\n [KEEP] {g.original.path}\n")
            for d in g.duplicates: log.append(f" [DUP]  {d.path}\n")
        self.logger.log("scan", "\n".join(log))

    def move_duplicates(self):
        if not self.validate_selection(): return
        to_move_groups = self.get_organized_groups()
        target = filedialog.askdirectory(title="Select Target Folder")
        if not target: return
        
        organizer = OrganizeMediaUseCase(self.file_system, self.logger)
        moved = organizer.move_files(to_move_groups, Path(target))
        
        log = [f"[MOVE] {datetime.now()}\nTarget: {target}\nMoved: {len(moved)}\n"]
        for old, new in moved: log.append(f"FROM: {old}\nTO:   {new}\n")
        self.logger.log("move", "\n".join(log))
        
        messagebox.showinfo("Success", f"Moved {len(moved)} files.")
        self.start_scan()

    def delete_duplicates(self):
        if not self.validate_selection(): return
        to_delete_groups = self.get_organized_groups()
        count = sum(len(g.duplicates) for g in to_delete_groups)
        if messagebox.askyesno("Confirm Delete", f"Delete {count} files?"):
            organizer = OrganizeMediaUseCase(self.file_system, self.logger)
            deleted = organizer.delete_files(to_delete_groups)
            
            log = [f"[DELETE] {datetime.now()}\nDeleted: {len(deleted)}\n"]
            for p in deleted: log.append(f"DELETED: {p}\n")
            self.logger.log("delete", "\n".join(log))
            
            messagebox.showinfo("Success", f"Deleted {len(deleted)} files.")
            self.start_scan()

if __name__ == "__main__":
    app = App()
    app.mainloop()
