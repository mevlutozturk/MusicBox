def open_vision_config(self):
    win = tk.Toplevel(self.root)
    win.title("Vision Piano Config")
    win.geometry("560x360")
    win.configure(bg=COLORS["panel"])

    frame_source_var = tk.StringVar(value=self.vision_piano.frame_source)
    cam_var = tk.StringVar(value=str(self.vision_piano.camera_index))
    url_var = tk.StringVar(value=self.vision_piano.snapshot_url)
    timeout_var = tk.StringVar(value=str(self.vision_piano.request_timeout))
    start_note_var = tk.StringVar(value=str(self.vision_piano.start_note))
    white_count_var = tk.StringVar(value=str(self.vision_piano.white_key_count))
    mirror_var = tk.IntVar(value=1 if self.vision_piano.mirror else 0)

    def label(text, row):
        tk.Label(win, text=text, bg=COLORS["panel"], fg=COLORS["text"]).grid(
            row=row, column=0, padx=10, pady=8, sticky="e"
        )

    label("Video Kaynağı", 0)
    tk.OptionMenu(win, frame_source_var, "camera", "snapshot").grid(row=0, column=1, padx=10, pady=8, sticky="w")

    label("PC Camera Index", 1)
    tk.Entry(win, textvariable=cam_var, width=12).grid(row=1, column=1, padx=10, pady=8, sticky="w")

    label("IP Webcam shot.jpg URL", 2)
    tk.Entry(win, textvariable=url_var, width=46).grid(row=2, column=1, padx=10, pady=8, sticky="w")

    label("Request Timeout", 3)
    tk.Entry(win, textvariable=timeout_var, width=12).grid(row=3, column=1, padx=10, pady=8, sticky="w")

    label("Start Note", 4)
    tk.Entry(win, textvariable=start_note_var, width=12).grid(row=4, column=1, padx=10, pady=8, sticky="w")

    label("White Key Count", 5)
    tk.Entry(win, textvariable=white_count_var, width=12).grid(row=5, column=1, padx=10, pady=8, sticky="w")

    tk.Checkbutton(
        win,
        text="Mirror",
        variable=mirror_var,
        bg=COLORS["panel"],
        fg=COLORS["text"],
        selectcolor=COLORS["panel"],
    ).grid(row=6, column=1, padx=10, pady=8, sticky="w")

    def apply():
        try:
            self.vision_piano.configure_source(
                frame_source=frame_source_var.get(),
                camera_index=int(cam_var.get()),
                snapshot_url=url_var.get().strip(),
                mirror=bool(mirror_var.get()),
                request_timeout=float(timeout_var.get()),
            )
            self.vision_piano.start_note = int(start_note_var.get())
            self.vision_piano.white_key_count = int(white_count_var.get())
            self.status_text.set("Vision config uygulandı")
        except Exception as exc:
            messagebox.showerror("Vision Config Hatası", str(exc), parent=win)

    def apply_and_start():
        apply()
        try:
            if not self.vision_piano.running:
                self.vision_piano.start()
            self.status_text.set("Vision Piano aktif")
        except Exception as exc:
            messagebox.showerror("Vision Piano Hatası", str(exc), parent=win)

    btn = dict(bg="#25304d", fg="white", activebackground="#324168", activeforeground="white", bd=0, padx=10, pady=6)
    tk.Button(win, text="Uygula", command=apply, **btn).grid(row=7, column=1, padx=10, pady=14, sticky="w")
    tk.Button(win, text="Uygula ve Başlat", command=apply_and_start, **btn).grid(row=7, column=1, padx=100, pady=14, sticky="w")
