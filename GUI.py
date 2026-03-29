import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from PIL import Image, ImageTk
import time
import re
import os
import player
import downloader
import functools
import pygame

class PlayerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("模块化音乐播放器")
        self.root.geometry("800x720")
        self.root.resizable(False, False)

        self.library = player.load_all_songs()
        self.playlists = player.load_playlists()
        self.current_playlist = "默认歌单"
        self.playlist_songs = []
        self.current_idx = -1
        self.selected_idx = None
        self.playing = False
        self.paused = False
        self.seeking = False
        self.start_time = 0
        self.duration = 0
        self.lyrics = []
        self.play_queue = []  # 动态播放列表

        self.setup_style()
        self.build_widgets()
        self.refresh_playlist_selector()
        self.load_playlist()

    def setup_style(self):
        self.bg = "#f0f0f0"
        self.root.configure(bg=self.bg)

    def build_widgets(self):
        # 封面
        self.cover_label = ttk.Label(self.root, background=self.bg)
        self.cover_label.pack(pady=8)
        self.set_default_cover()

        # 歌曲标题
        self.title_label = ttk.Label(self.root, text="未播放", font=("微软雅黑", 14, "bold"), background=self.bg)
        self.title_label.pack()

        # 歌词
        self.lyric_label = tk.Label(self.root, text="暂无歌词", font=("微软雅黑", 12),
                                    bg=self.bg, fg="#333", height=3)
        self.lyric_label.pack(pady=5)

        # 进度条
        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Scale(self.root, variable=self.progress_var, from_=0, to=100,
                                 orient=tk.HORIZONTAL, length=650)
        self.progress.pack(pady=4)
        self.progress.bind("<ButtonPress-1>", lambda e: setattr(self, 'seeking', True))
        self.progress.bind("<ButtonRelease-1>", self.seek_on_release)
        self.time_label = ttk.Label(self.root, text="00:00 / 00:00", background=self.bg)
        self.time_label.pack()

        # 播放控制
        ctrl = ttk.Frame(self.root)
        ctrl.pack(pady=6)
        ttk.Button(ctrl, text="上一首", command=self.prev).grid(row=0, column=0, padx=4)
        ttk.Button(ctrl, text="播放", command=self.play).grid(row=0, column=1, padx=4)
        ttk.Button(ctrl, text="暂停", command=self.pause).grid(row=0, column=2, padx=4)
        ttk.Button(ctrl, text="下一首", command=self.next).grid(row=0, column=3, padx=4)

        # 音量
        vol = ttk.Frame(self.root)
        vol.pack(pady=4)
        ttk.Label(vol, text="音量", background=self.bg).grid(row=0, column=0)
        self.vol_var = tk.IntVar(value=80)
        self.volume_scale = ttk.Scale(vol, variable=self.vol_var, from_=0, to=100,
                       orient=tk.HORIZONTAL, command=self.set_volume)
        self.volume_scale.grid(row=0, column=1, padx=10)
        self.volume_scale.bind("<ButtonRelease-1>", self.set_volume_click)
        player.set_volume(0.8)

        # 歌单选择
        pl_frame = ttk.Frame(self.root)
        pl_frame.pack(pady=4)
        self.pl_var = tk.StringVar()
        self.pl_combo = ttk.Combobox(pl_frame, textvariable=self.pl_var, state="readonly", width=20)
        self.pl_combo.grid(row=0, column=0, padx=5)
        self.pl_combo.bind("<<ComboboxSelected>>", self.switch_playlist)
        ttk.Button(pl_frame, text="新建歌单", command=self.create_pl).grid(row=0, column=1, padx=4)
        ttk.Button(pl_frame, text="删除歌单", command=self.delete_pl).grid(row=0, column=2, padx=4)

        # 列表排序
        sort_frame = ttk.Frame(self.root)
        sort_frame.pack(pady=4)
        ttk.Button(sort_frame, text="↑ 上移", command=self.move_up).pack(side=tk.LEFT, padx=3)
        ttk.Button(sort_frame, text="↓ 下移", command=self.move_down).pack(side=tk.LEFT, padx=3)

        # 歌单信息标签
        self.playlist_info = ttk.Label(self.root, text="歌曲数: 0", background=self.bg)
        self.playlist_info.pack()

        # 歌曲列表（带滚动条）
        list_frame = ttk.Frame(self.root)
        list_frame.pack(pady=6, fill=tk.BOTH, expand=True)
        
        self.listbox = tk.Listbox(list_frame, font=("微软雅黑", 11), height=15)
        self.listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.listbox.config(yscrollcommand=scrollbar.set)
        
        self.listbox.bind("<Button-1>", self.play_selected)
        self.listbox.bind("<Button-3>", self.show_context_menu)

        # 下载区
        dl_frame = ttk.Frame(self.root)
        dl_frame.pack(pady=4)
        ttk.Label(dl_frame, text="YouTube链接", background=self.bg).grid(row=0, column=0)
        self.yt_entry = ttk.Entry(dl_frame, width=50)
        self.yt_entry.grid(row=0, column=1, padx=5)
        ttk.Button(dl_frame, text="下载到歌手文件夹", command=self.open_download_dialog).grid(row=0, column=2)

        self.update_loop()

    def set_default_cover(self):
        img = Image.new("RGB", (200, 200), "#ddd")
        self.default_cover = ImageTk.PhotoImage(img)
        self.cover_label.config(image=self.default_cover)

    def refresh_playlist_selector(self):
        names = list(self.playlists.keys())
        self.pl_combo["values"] = names
        if self.current_playlist in names:
            self.pl_combo.set(self.current_playlist)

    def load_playlist(self):
        order = player.get_playlist(self.current_playlist)
        self.play_queue = order[:]  # 复制到播放列表
        self.load_queue()  # 加载队列到显示
        if self.playlist_songs:
            self.current_idx = 0
        else:
            self.current_idx = -1

    def load_queue(self):
        self.playlist_songs = []
        for key in self.play_queue:
            if key in self.library:
                self.playlist_songs.append(self.library[key])
        self.listbox.delete(0, tk.END)
        for idx, s in enumerate(self.playlist_songs):
            self.listbox.insert(tk.END, s["title"])
            self._update_listbox_line_style(idx)
        self.selected_idx = None
        # 更新歌曲数
        self.playlist_info.config(text=f"歌曲数: {len(self.playlist_songs)}")

    def _update_listbox_line_style(self, idx):
        if self.selected_idx == idx:
            bg = "#aed6ff"
            fg = "#000"
        else:
            if idx % 2 == 0:
                bg = "#e8e8e8"
            else:
                bg = "#d0d0d0"
            fg = "#000"
        self.listbox.itemconfig(idx, background=bg, foreground=fg)

    def _refresh_all_listbox_styles(self):
        for i in range(len(self.playlist_songs)):
            self._update_listbox_line_style(i)

    def remove_from_queue(self, idx):
        if 0 <= idx < len(self.play_queue):
            song_title = self.playlist_songs[idx]["title"]
            if messagebox.askyesno("确认删除", f"确定从播放列表中删除 '{song_title}' 吗？"):
                # 保存当前滚动位置
                yscroll = self.listbox.yview()
                del self.play_queue[idx]
                if idx <= self.current_idx:
                    self.current_idx -= 1
                self.load_queue()
                # 恢复滚动位置
                self.listbox.yview_moveto(yscroll[0])
                # 如果删除后播放列表为空，重置状态
                if not self.playlist_songs:
                    pygame.mixer.music.stop()
                    self.current_idx = -1
                    self.selected_idx = -1
                    self._refresh_all_listbox_styles()
                    # 重置UI到初始状态
                    self.title_label.config(text="未播放")
                    self.lyric_label.config(text="暂无歌词")
                    self.time_label.config(text="00:00 / 00:00")
                    self.progress_var.set(0)
                    self.vol_var.set(80)
                    player.set_volume(0.8)

    def remove_from_queue_by_key(self, song_key):
        if song_key in self.play_queue:
            idx = self.play_queue.index(song_key)
            self.remove_from_queue(idx)
        else:
            messagebox.showinfo("提示", "该歌曲不在当前播放队列中")

    def switch_playlist(self, _):
        self.current_playlist = self.pl_var.get()
        self.load_playlist()

    def create_pl(self):
        name = simpledialog.askstring("新建歌单", "歌单名称")
        if not name:
            messagebox.showwarning("提示", "歌单名称不能为空")
            return
        name = name.strip()
        if not name:
            messagebox.showwarning("提示", "歌单名称不能为空")
            return
        if name in self.playlists:
            messagebox.showwarning("提示", "歌单名称已存在")
            return
        try:
            # 简单检查 JSON 兼容性
            import json
            json.dumps({name: []})
        except:
            messagebox.showwarning("提示", "歌单名称包含无效字符")
            return
        player.create_playlist(name)
        self.playlists = player.load_playlists()
        self.refresh_playlist_selector()
        messagebox.showinfo("成功", f"歌单 '{name}' 创建成功")

    def delete_pl(self):
        name = self.current_playlist
        if messagebox.askyesno("确认删除", f"确定删除歌单 '{name}' 吗？此操作不可撤销。"):
            player.delete_playlist(name)
            self.playlists = player.load_playlists()
            self.current_playlist = list(self.playlists.keys())[0] if self.playlists else "默认歌单"
            self.refresh_playlist_selector()
            self.load_playlist()

    def play(self):
        if not self.playlist_songs or self.playing:
            return
        song = self.playlist_songs[self.current_idx]
        if self.paused:
            player.unpause()
            self.paused = False
        else:
            player.play_song(song["mp3"], start=0.0)
            self.start_time = time.time()
            self.duration = player.get_duration(song["mp3"])
            self.title_label.config(text=song["title"])
            self.load_cover(song["cover"])
            self.load_lyrics(song["lrc"])
        self.playing = True

    def pause(self):
        if not self.playing:
            return
        player.pause()
        self.playing = False
        self.paused = True

    def prev(self):
        if not self.playlist_songs:
            return
        if self.current_idx < 0:
            self.current_idx = 0
        else:
            self.current_idx = (self.current_idx - 1) % len(self.playlist_songs)
        player.stop()
        self.playing = False
        self.paused = False
        self.play()

    def next(self):
        if not self.playlist_songs:
            return
        if self.current_idx < 0:
            self.current_idx = 0
        else:
            self.current_idx = (self.current_idx + 1) % len(self.playlist_songs)
        player.stop()
        self.playing = False
        self.paused = False
        self.play()

    def play_selected(self, event):
        if not self.playlist_songs:
            return
        idx = self.listbox.nearest(event.y)
        if idx < 0 or idx >= len(self.playlist_songs):
            return

        if self.selected_idx is None:
            # 没有选中行: 选中当前行
            self.selected_idx = idx
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(idx)
            self._refresh_all_listbox_styles()
            return

        if idx != self.selected_idx:
            # 点击新的行，改变选中但不播放
            self.selected_idx = idx
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(idx)
            self._refresh_all_listbox_styles()
            return

        # 点击的是已选中的行 - 播放
        self.selected_idx = idx
        self.current_idx = idx
        self.paused = False
        self.playing = False
        self.play()

    def seek_on_release(self, event):
        # 计算点击位置的百分比
        width = self.progress.winfo_width()
        if width > 0:
            value = (event.x / width) * 100
            value = max(0, min(100, value))  # 确保在0-100
            self.progress_var.set(value)
            if self.playlist_songs and self.current_idx >= 0 and self.duration > 0:
                position = (value / 100) * self.duration
                song = self.playlist_songs[self.current_idx]
                player.seek_to(song["mp3"], position)
                self.start_time = time.time() - position
                self.paused = False
                self.playing = True
        self.seeking = False

    def set_volume_click(self, event):
        width = self.volume_scale.winfo_width()
        if width > 0:
            value = (event.x / width) * 100
            value = max(0, min(100, value))
            self.vol_var.set(int(value))

    def set_volume(self, val):
        v = float(val) / 100
        player.set_volume(v)


    def _add_song_to_pl(self, pl_name):
        song_key = self.current_song_key
        order = player.get_playlist(pl_name)
        if song_key not in order:
            order.append(song_key)
            self.playlists[pl_name] = order
            player.save_playlists(self.playlists)
            messagebox.showinfo("成功", f"歌曲已添加到歌单 '{pl_name}'")
        else:
            messagebox.showinfo("提示", "歌曲已在该歌单中")

    def _remove_from_playlist(self):
        if self.selected_idx is None or self.selected_idx < 0 or self.selected_idx >= len(self.playlist_songs):
            return
        song_title = self.playlist_songs[self.selected_idx]["title"]
        if messagebox.askyesno("确认删除", f"确定从歌单 '{self.current_playlist}' 中删除歌曲 '{song_title}' 吗？"):
            song_key = self.current_song_key
            order = self.playlists.get(self.current_playlist, [])
            if song_key in order:
                order.remove(song_key)
                self.playlists[self.current_playlist] = order
                player.save_playlists(self.playlists)
                messagebox.showinfo("成功", f"歌曲已从歌单 '{self.current_playlist}' 中删除")
            else:
                messagebox.showinfo("提示", "歌曲不在该歌单中")

    def show_context_menu(self, event):
        if not self.playlist_songs:
            return
        idx = self.listbox.nearest(event.y)
        if idx < 0 or idx >= len(self.playlist_songs):
            return
        # 检查是否在空白区域
        try:
            bbox = self.listbox.bbox(idx)
            if bbox and event.y > bbox[1] + bbox[3]:
                return  # 空白区域，无反应
        except:
            return
        # 设置选中行
        self.selected_idx = idx
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(idx)
        self._refresh_all_listbox_styles()
        # 存储当前歌曲 key
        self.current_song_key = self.playlist_songs[idx]["key"]
        # 创建右键菜单
        menu = tk.Menu(self.root, tearoff=0)
        # 子菜单：添加到歌单
        add_menu = tk.Menu(menu, tearoff=0)
        for pl_name in self.playlists.keys():
            add_menu.add_command(label=pl_name, command=functools.partial(self._add_song_to_pl, pl_name))
        menu.add_cascade(label="添加到歌单", menu=add_menu)
        menu.add_command(label="从播放列表中删除", command=lambda: self.remove_from_queue(idx))
        if self.current_playlist != "默认歌单":
            menu.add_command(label="从歌单删除", command=self._remove_from_playlist)
        menu.add_command(label="占位符1", command=lambda: None)
        menu.add_command(label="占位符2", command=lambda: None)
        menu.post(event.x_root, event.y_root)

    def move_up(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        order = player.get_playlist(self.current_playlist)
        if idx <= 0:
            return
        order = player.move_item(order, order[idx], "up")
        pls = player.load_playlists()
        pls[self.current_playlist] = order
        player.save_playlists(pls)
        self.load_playlist()

    def move_down(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        order = player.get_playlist(self.current_playlist)
        if idx >= len(order)-1:
            return
        order = player.move_item(order, order[idx], "down")
        pls = player.load_playlists()
        pls[self.current_playlist] = order
        player.save_playlists(pls)
        self.load_playlist()

    def load_cover(self, path):
        try:
            im = Image.open(path).resize((200, 200), Image.Resampling.LANCZOS)
            self.cover = ImageTk.PhotoImage(im)
            self.cover_label.config(image=self.cover)
        except:
            self.cover_label.config(image=self.default_cover)

    def load_lyrics(self, path):
        self.lyrics = []
        if not path or not os.path.exists(path):
            self.lyric_label.config(text="暂无歌词")
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                lines = f.readlines()
            for line in lines:
                m = re.match(r"\[(\d+):(\d+\.\d+)\](.*)", line.strip())
                if m:
                    sec = int(m[1])*60 + float(m[2])
                    self.lyrics.append((sec, m[3].strip()))
        except:
            self.lyric_label.config(text="歌词加载失败")

    def update_lyric(self):
        if not self.playing or not self.lyrics:
            return
        now = time.time() - self.start_time
        for t, txt in reversed(self.lyrics):
            if t <= now:
                self.lyric_label.config(text=txt)
                break

    def update_loop(self):
        if self.playing and player.is_playing():
            now = time.time() - self.start_time
            if self.duration > 0:
                progress_percent = (now / self.duration) * 100
                if not self.seeking:
                    self.progress_var.set(progress_percent)
            t1 = time.strftime("%M:%S", time.gmtime(now))
            t2 = time.strftime("%M:%S", time.gmtime(self.duration))
            self.time_label.config(text=f"{t1} / {t2}")
            self.update_lyric()
        elif self.playing:
            self.next()
        self.root.after(200, self.update_loop)

    def open_download_dialog(self):
        artist = simpledialog.askstring("保存到", "歌手文件夹名称")
        if not artist:
            return
        url = self.yt_entry.get().strip()
        if not url:
            messagebox.showwarning("提示", "输入链接")
            return
        target = os.path.join(player.SONGS_ROOT, artist)
        def cb(ok, msg):
            if ok:
                self.library = player.load_all_songs()
                messagebox.showinfo("完成", msg)
            else:
                messagebox.showerror("失败", msg)
        downloader.download_yt_audio(url, target, cb)