import os
import sqlite3
import customtkinter as ctk

# Force local desktop rendering layer 
os.environ["QT_QPA_PLATFORM"] = "xcb"

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


class AuraAdminDashboard(ctk.CTk):

    def __init__(self):
        super().__init__()

        self.title("AURA // Secure Matrix Administrator Control")
        self.geometry("900x580")
        self.resizable(False, False)
        self.configure(fg_color="#0F1015")

        self.db_path = "system_matrix.db"
        self.selected_user_id = None

        # Main Layout split into two side panels
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # ------------------ LEFT ROSTER LIST VIEW ------------------
        self.left_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.left_frame.grid(row=0, column=0, padx=25, pady=20, sticky="nsew")

        self.title_label = ctk.CTkLabel(
            self.left_frame,
            text="BIOMETRIC VAULT CORES // REGISTERED USERS",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            text_color="#565D6D",
        )
        self.title_label.pack(anchor="w", pady=(10, 10))

        # Scrollable container window to house live user list rows
        self.scroll_container = ctk.CTkScrollableFrame(
            self.left_frame,
            fg_color="#16171E",
            corner_radius=12,
            border_color="#262938",
            border_width=1,
        )
        self.scroll_container.pack(fill="both", expand=True)

        # ------------------ RIGHT EDITING DASHBOARD ------------------
        self.right_frame = ctk.CTkFrame(
            self, fg_color="#16171E", corner_radius=16, width=280
        )
        self.right_frame.grid(
            row=0, column=1, padx=(5, 25), pady=45, sticky="nsew"
        )
        self.right_frame.grid_propagate(False)

        self.meta_title = ctk.CTkLabel(
            self.right_frame,
            text="IDENTITY MANAGEMENT",
            font=ctk.CTkFont(family="Inter", size=13, weight="bold"),
            text_color="#FFFFFF",
        )
        self.meta_title.pack(anchor="w", padx=20, pady=(25, 5))

        self.meta_sub = ctk.CTkLabel(
            self.right_frame,
            text="Select an active matrix row to alter permissions.",
            font=ctk.CTkFont(family="Inter", size=11),
            text_color="#7E8494",
            wraplength=240,
            justify="left",
        )
        self.meta_sub.pack(anchor="w", padx=20, pady=(0, 20))

        # User Selection Indicator Label
        self.selection_status_label = ctk.CTkLabel(
            self.right_frame,
            text="NO USER SELECTED",
            font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
            text_color="#565D6D",
            fg_color="#1E202B",
            height=35,
            corner_radius=6,
        )
        self.selection_status_label.pack(fill="x", padx=20, pady=10)

        # Alias entry modification input
        self.name_entry = ctk.CTkEntry(
            self.right_frame,
            placeholder_text="Modify user identity alias",
            height=40,
            fg_color="#1E202B",
            border_color="#262938",
            border_width=1,
            corner_radius=8,
            text_color="#FFFFFF",
            placeholder_text_color="#565D6D",
            font=ctk.CTkFont(family="Inter", size=12),
        )
        self.name_entry.pack(fill="x", padx=20, pady=10)

        self.update_btn = ctk.CTkButton(
            self.right_frame,
            text="Commit Name Change",
            fg_color="#3B82F6",
            hover_color="#2563EB",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            height=40,
            corner_radius=8,
            command=self.commit_name_change,
            state="disabled",
        )
        self.update_btn.pack(fill="x", padx=20, pady=5)

        self.divider = ctk.CTkFrame(
            self.right_frame, height=1, fg_color="#262938"
        )
        self.divider.pack(fill="x", padx=20, pady=20)

        # Danger zone button to delete biometric profile completely
        self.delete_btn = ctk.CTkButton(
            self.right_frame,
            text="Shred Biometric Record",
            fg_color="#EF4444",
            hover_color="#DC2626",
            text_color="#FFFFFF",
            font=ctk.CTkFont(family="Inter", size=12, weight="bold"),
            height=40,
            corner_radius=8,
            command=self.revoke_access_profile,
            state="disabled",
        )
        self.delete_btn.pack(fill="x", padx=20, pady=5)

        # Pull initial record snapshot into view container layout
        self.refresh_roster_matrix()

    def get_db_connection(self):
        if not os.path.exists(self.db_path):
            return None
        return sqlite3.connect(self.db_path)

    def refresh_roster_matrix(self):
        """Clears out the scrolling list window and loads all database users dynamically."""
        for widget in self.scroll_container.winfo_children():
            widget.destroy()

        conn = self.get_db_connection()
        if not conn:
            return
        cursor = conn.cursor()

        try:
            cursor.execute("SELECT id, name FROM users")
            rows = cursor.fetchall()
        except sqlite3.OperationalError:
            rows = []
        finally:
            conn.close()

        if not rows:
            no_user_lbl = ctk.CTkLabel(
                self.scroll_container,
                text="⚠️ No biometric records registered in database safe.",
                font=ctk.CTkFont(family="Inter", size=13),
                text_color="#7E8494",
            )
            no_user_lbl.pack(pady=40)
            return

        # Map each user to a clickable custom UI card element row
        for user_id, name in rows:
            row_frame = ctk.CTkFrame(
                self.scroll_container, fg_color="#1E202B", height=50, corner_radius=8
            )
            row_frame.pack(fill="x", pady=4, padx=5)
            row_frame.pack_propagate(False)

            info_lbl = ctk.CTkLabel(
                row_frame,
                text=f"  ID #{user_id}   |   {name}",
                font=ctk.CTkFont(family="Courier", size=13, weight="bold"),
                text_color="#A3AED0",
            )
            info_lbl.pack(side="left", padx=10)

            # Interactive button to pick target row to operate on
            select_btn = ctk.CTkButton(
                row_frame,
                text="SELECT",
                width=70,
                height=30,
                fg_color="#262938",
                hover_color="#3F445C",
                text_color="#FFFFFF",
                font=ctk.CTkFont(family="Inter", size=11, weight="bold"),
                command=lambda uid=user_id, uname=name: self.handle_row_selection(uid, uname),
            )
            select_btn.pack(side="right", padx=10, pady=10)

    def handle_row_selection(self, uid, uname):
        self.selected_user_id = uid
        self.selection_status_label.configure(
            text=f"TARGET // ID #{uid} ({uname.upper()})",
            text_color="#3B82F6",
        )
        self.name_entry.delete(0, "end")
        self.name_entry.insert(0, uname)

        # Unlock button triggers
        self.update_btn.configure(state="normal")
        self.delete_btn.configure(state="normal")

    def commit_name_change(self):
        new_name = self.name_entry.get().strip()
        if not self.selected_user_id or not new_name:
            return

        conn = self.get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE users SET name = ? WHERE id = ?",
                (new_name, self.selected_user_id),
            )
            conn.commit()
            conn.close()

            self.reset_control_dashboard()
            self.refresh_roster_matrix()

    def revoke_access_profile(self):
        if not self.selected_user_id:
            return

        conn = self.get_db_connection()
        if conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM users WHERE id = ?", (self.selected_user_id,))
            conn.commit()
            conn.close()

            self.reset_control_dashboard()
            self.refresh_roster_matrix()

    def reset_control_dashboard(self):
        self.selected_user_id = None
        self.selection_status_label.configure(
            text="NO USER SELECTED", text_color="#565D6D"
        )
        self.name_entry.delete(0, "end")
        self.update_btn.configure(state="disabled")
        self.delete_btn.configure(state="disabled")


if __name__ == "__main__":
    app = AuraAdminDashboard()
    app.mainloop()