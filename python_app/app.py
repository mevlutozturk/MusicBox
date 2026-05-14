from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from config import APP_TITLE, COLORS, FPS, MOTORS, DEFAULT_BAUDRATE
from keyboard_input import KeyboardMapper, LiveKeyboardState
from midi_input import MidiInputManager
from midi_parser import MidiParser
from playback import PlaybackEngine
from renderer import PianoRollRenderer
from serial_comm import ArduinoSerial
from soundfont_player import SoundFontPlayer
from vision_piano import VisionPiano
class PianoRollApp:
    def __init__(self, root: tk.Tk):
        self.root=root; self.root.title(APP_TITLE); self.root.configure(bg=COLORS['bg']); self.root.attributes('-fullscreen', True); self.root.bind('<Escape>', lambda e: self.root.attributes('-fullscreen', False)); self.root.bind('<F11>', lambda e: self.toggle_fullscreen()); self.root.protocol('WM_DELETE_WINDOW', self.on_close)
        self.midi=MidiParser(); self.arduino=ArduinoSerial(); self.soundfont=SoundFontPlayer(); self.playback=PlaybackEngine(self.midi,self.arduino,self.soundfont); self.keyboard_mapper=KeyboardMapper(str(Path(__file__).with_name('keyboard_map.json'))); self.keyboard_state=LiveKeyboardState(); self.midi_input=MidiInputManager(); self.vision_piano=VisionPiano(self.playback)
        self.status_text=tk.StringVar(value='MIDI yüklenmedi'); self.song_text=tk.StringVar(value='Dosya: -'); self.conn_text=tk.StringVar(value='Arduino: bağlı değil'); self.sf2_text=tk.StringVar(value='SoundFont: seçilmedi'); self.live_midi_text=tk.StringVar(value='MIDI Input: bağlı değil'); self.port_var=tk.StringVar(value=''); self.midi_in_var=tk.StringVar(value='')
        self.build_ui(); self.renderer=PianoRollRenderer(self.canvas,self.midi,self.playback); self.refresh_ports(); self.refresh_midi_inputs(); self.schedule_next_frame()
    def build_ui(self):
        top=tk.Frame(self.root,bg=COLORS['panel'],height=56); top.pack(side='top',fill='x')
        btn=dict(bg='#25304d',fg='white',activebackground='#324168',activeforeground='white',bd=0,padx=10,pady=6)
        for text,cmd in [('MIDI Aç',self.load_midi),('SF2 Aç',self.load_soundfont),('Instrument Assign',self.open_instrument_assignment_window),('Vision Piano',self.toggle_vision_piano),('Vision Config',self.open_vision_config),('Oynat',self.play),('Duraklat',self.pause),('Durdur',self.stop),('Port Yenile',self.refresh_ports),('Bağlan',self.connect_serial),('MIDI IN Yenile',self.refresh_midi_inputs),('MIDI IN Bağlan',self.connect_midi_input),('Panik',self.panic)]:
            tk.Button(top,text=text,command=cmd,**btn).pack(side='left',padx=4,pady=8)
        self.port_menu=tk.OptionMenu(top,self.port_var,''); self.port_menu.config(bg='#25304d',fg='white',activebackground='#324168',bd=0,highlightthickness=0); self.port_menu['menu'].config(bg='#25304d',fg='white'); self.port_menu.pack(side='left',padx=8)
        self.midi_in_menu=tk.OptionMenu(top,self.midi_in_var,''); self.midi_in_menu.config(bg='#25304d',fg='white',activebackground='#324168',bd=0,highlightthickness=0); self.midi_in_menu['menu'].config(bg='#25304d',fg='white'); self.midi_in_menu.pack(side='left',padx=8)
        for var in [self.song_text,self.sf2_text,self.conn_text,self.status_text]: tk.Label(top,textvariable=var,bg=COLORS['panel'],fg=COLORS['text']).pack(side='left',padx=10)
        self.canvas=tk.Canvas(self.root,bg=COLORS['bg'],highlightthickness=0); self.canvas.pack(side='top',fill='both',expand=True); self.canvas.bind('<Configure>', lambda e: self.renderer.redraw() if hasattr(self,'renderer') else None)
        self.root.bind('<space>', lambda e: self.play() if not self.playback.playing else self.pause()); self.root.bind('<KeyPress>', self.on_key_press); self.root.bind('<KeyRelease>', self.on_key_release)
    def toggle_fullscreen(self): self.root.attributes('-fullscreen', not bool(self.root.attributes('-fullscreen')))
    def toggle_vision_piano(self):
        try:
            self.vision_piano.toggle()
            self.status_text.set('Vision Piano aktif' if self.vision_piano.running else 'Vision Piano kapalı')
        except Exception as exc:
            messagebox.showerror('Vision Piano hatası', str(exc))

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

        btn = dict(bg="#25304d", fg="white", activebackground="#324168", activeforeground="white", bd=0, padx=10,
                   pady=6)
        tk.Button(win, text="Uygula", command=apply, **btn).grid(row=7, column=1, padx=10, pady=14, sticky="w")
        tk.Button(win, text="Uygula ve Başlat", command=apply_and_start, **btn).grid(row=7, column=1, padx=100, pady=14,
                                                                                     sticky="w")

    def load_midi(self):
        path=filedialog.askopenfilename(title='MIDI Dosyası Seç',filetypes=[('MIDI files','*.mid *.midi'),('All files','*.*')])
        if not path: return
        try: self.midi.load(path,MOTORS)
        except Exception as exc: messagebox.showerror('MIDI yükleme hatası',str(exc)); return
        self.song_text.set(f'Dosya: {Path(path).name}'); self.playback.reset(); self.update_assignment_status(); self.renderer.redraw()
    def update_assignment_status(self):
        lines=self.midi.get_assignment_lines(); txt=' | '.join(lines[:3]); extra='' if len(lines)<=3 else f' | +{len(lines)-3} daha'; self.status_text.set(f'{len(self.midi.events)} nota | {txt}{extra}')
    def open_instrument_assignment_window(self):
        if not self.midi.events: messagebox.showwarning('MIDI yok','Önce MIDI dosyası yükle.'); return
        win=tk.Toplevel(self.root); win.title('Runtime Instrument -> Motor Group Assignment'); win.geometry('950x560'); win.configure(bg=COLORS['panel'])
        tk.Label(win,text='MIDI dosyasındaki enstrümanları runtime olarak motor gruplarına ata.',bg=COLORS['panel'],fg=COLORS['text']).pack(pady=8)
        cols=('name','count','start','end','group'); tree=ttk.Treeview(win,columns=cols,show='headings',height=16)
        for c,t,w in [('name','Enstrüman',360),('count','Nota Sayısı',90),('start','Motor Başlangıç',120),('end','Motor Bitiş',100),('group','Grup Adı',160)]: tree.heading(c,text=t); tree.column(c,width=w,anchor='center' if c!='name' else 'w')
        tree.pack(fill='both',expand=True,padx=12,pady=8)
        form=tk.Frame(win,bg=COLORS['panel']); form.pack(fill='x',padx=12,pady=8); selected={'key':None}; group_var=tk.StringVar(); start_var=tk.StringVar(); end_var=tk.StringVar()
        for i,(label,var) in enumerate([('Grup Adı',group_var),('Start Motor',start_var),('End Motor',end_var)]):
            tk.Label(form,text=label,bg=COLORS['panel'],fg=COLORS['text']).grid(row=0,column=i*2,padx=6); tk.Entry(form,textvariable=var,width=14).grid(row=0,column=i*2+1,padx=6)
        def refresh_tree():
            for iid in tree.get_children(): tree.delete(iid)
            for item in self.midi.list_instruments():
                key=item['key']; group,motors=self.midi.runtime_assignments.get(key,('Unassigned',[])); start=motors[0] if motors else ''; end=motors[-1] if motors else ''; tree.insert('', 'end', iid=f'{key[0]}:{key[1]}', values=(item['name'],item['note_count'],start,end,group))
        def on_select(_=None):
            sel=tree.selection()
            if not sel: return
            ch,prog=sel[0].split(':'); key=(int(ch),int(prog)); selected['key']=key; group,motors=self.midi.runtime_assignments.get(key,('Group',[0])); group_var.set(group); start_var.set(str(motors[0] if motors else 0)); end_var.set(str(motors[-1] if motors else 0))
        def apply_selected():
            if selected['key'] is None: return
            try: start=int(start_var.get()); end=int(end_var.get())
            except ValueError: messagebox.showerror('Hata','Motor değerleri sayı olmalı.',parent=win); return
            self.midi.set_assignment(selected['key'],group_var.get(),start,end,MOTORS); self.midi.apply_runtime_assignments(MOTORS); self.playback.reset(); refresh_tree(); self.update_assignment_status(); self.renderer.redraw()
        def auto_assign(): self.midi.auto_assign_instruments(MOTORS); self.playback.reset(); refresh_tree(); self.update_assignment_status(); self.renderer.redraw()
        tree.bind('<<TreeviewSelect>>', on_select); bar=tk.Frame(win,bg=COLORS['panel']); bar.pack(fill='x',padx=12,pady=8); btn=dict(bg='#25304d',fg='white',activebackground='#324168',activeforeground='white',bd=0,padx=10,pady=6)
        tk.Button(bar,text='Seçileni Uygula',command=apply_selected,**btn).pack(side='left',padx=4); tk.Button(bar,text='Otomatik Dağıt',command=auto_assign,**btn).pack(side='left',padx=4); tk.Label(win,text=f'Motor aralığı: 0-{MOTORS-1}',bg=COLORS['panel'],fg='#9fb2ff').pack(pady=6); refresh_tree()
    def load_soundfont(self):
        path=filedialog.askopenfilename(title='SoundFont Seç',filetypes=[('SoundFont files','*.sf2 *.sf3'),('All files','*.*')])
        if not path: return
        try: self.soundfont.start(); self.soundfont.load_sf2(path)
        except Exception as exc: messagebox.showerror('SoundFont hatası',str(exc)); return
        self.sf2_text.set(f'SoundFont: {Path(path).name}')
    def refresh_ports(self):
        ports=self.arduino.list_ports() or ['']; menu=self.port_menu['menu']; menu.delete(0,'end')
        for p in ports: menu.add_command(label=p,command=lambda value=p:self.port_var.set(value))
        self.port_var.set(ports[0])
    def connect_serial(self):
        port=self.port_var.get().strip()
        if not port: return
        try: self.arduino.connect(port,DEFAULT_BAUDRATE); self.conn_text.set(f'Arduino: {port}')
        except Exception as exc: messagebox.showerror('Seri bağlantı hatası',str(exc))
    def refresh_midi_inputs(self):
        ports=self.midi_input.list_ports() or ['']; menu=self.midi_in_menu['menu']; menu.delete(0,'end')
        for p in ports: menu.add_command(label=p,command=lambda value=p:self.midi_in_var.set(value))
        self.midi_in_var.set(ports[0])
    def connect_midi_input(self):
        port=self.midi_in_var.get().strip()
        if not port: return
        try: self.midi_input.connect(port); self.live_midi_text.set(f'MIDI Input: {port}')
        except Exception as exc: messagebox.showerror('MIDI input hatası',str(exc))
    def play(self):
        if not self.midi.events: self.status_text.set('Önce MIDI yükle'); return
        self.playback.play()
    def pause(self): self.playback.pause()
    def stop(self): self.playback.stop(); self.keyboard_state.clear()
    def panic(self): self.playback.stop(); self.keyboard_state.clear()
    def on_key_press(self,event):
        key=(event.keysym or event.char or '').lower(); note=self.keyboard_mapper.get_note(key)
        if note is not None and self.keyboard_state.press(key): self.playback.trigger_live_note_on(note)
    def on_key_release(self,event):
        key=(event.keysym or event.char or '').lower(); note=self.keyboard_mapper.get_note(key)
        if note is not None and self.keyboard_state.release(key): self.playback.trigger_live_note_off(note)
    def poll_live_midi(self):
        for msg in self.midi_input.poll():
            if msg.type=='note_on' and msg.velocity>0: self.playback.trigger_live_note_on(msg.note,msg.velocity)
            elif msg.type=='note_off' or (msg.type=='note_on' and msg.velocity==0): self.playback.trigger_live_note_off(msg.note)
    def on_frame(self): self.poll_live_midi(); self.vision_piano.update(); self.playback.update(); self.renderer.redraw(); self.schedule_next_frame()
    def schedule_next_frame(self): self.root.after(int(1000/FPS), self.on_frame)
    def on_close(self):
        try: self.vision_piano.stop(); self.arduino.panic(MOTORS); self.arduino.disconnect(); self.soundfont.close(); self.midi_input.disconnect()
        finally: self.root.destroy()
