import os
import json
import pygame
from mutagen.mp3 import MP3

pygame.mixer.init()

BASE = os.path.dirname(os.path.abspath(__file__))
SONGS_ROOT = os.path.join(BASE, "songs")
PLAYLIST_PATH = os.path.join(BASE, "playlists.json")

def load_all_songs():
    library = {}
    if not os.path.exists(SONGS_ROOT):
        return library
    for artist in os.listdir(SONGS_ROOT):
        artist_path = os.path.join(SONGS_ROOT, artist)
        if not os.path.isdir(artist_path):
            continue
        for song_folder in os.listdir(artist_path):
            song_path = os.path.join(artist_path, song_folder)
            if not os.path.isdir(song_path):
                continue
            mp3 = None
            lrc = None
            cover = None
            for f in os.listdir(song_path):
                if f.lower().endswith(".mp3"):
                    mp3 = os.path.join(song_path, f)
                if f.lower().endswith(".lrc"):
                    lrc = os.path.join(song_path, f)
                if f.lower().endswith((".jpg", ".png", ".jpeg")):
                    cover = os.path.join(song_path, f)
            if mp3:
                key = f"{artist}/{song_folder}"
                library[key] = {
                    "key": key,
                    "artist": artist,
                    "title": song_folder,
                    "mp3": mp3,
                    "lrc": lrc,
                    "cover": cover
                }
    return library

def load_playlists():
    if not os.path.exists(PLAYLIST_PATH):
        return {"默认歌单": []}
    with open(PLAYLIST_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

def save_playlists(pls):
    with open(PLAYLIST_PATH, "w", encoding="utf-8") as f:
        json.dump(pls, f, ensure_ascii=False, indent=2)

def get_playlist(name):
    pls = load_playlists()
    return pls.get(name, [])

def add_to_playlist(pl_name, song_key):
    pls = load_playlists()
    if pl_name not in pls:
        pls[pl_name] = []
    if song_key not in pls[pl_name]:
        pls[pl_name].append(song_key)
    save_playlists(pls)

def remove_from_playlist(pl_name, song_key):
    pls = load_playlists()
    if pl_name in pls and song_key in pls[pl_name]:
        pls[pl_name].remove(song_key)
        save_playlists(pls)

def move_item(seq, item, direction):
    if item not in seq:
        return seq
    idx = seq.index(item)
    if direction == "up" and idx > 0:
        seq[idx], seq[idx-1] = seq[idx-1], seq[idx]
    if direction == "down" and idx < len(seq)-1:
        seq[idx], seq[idx+1] = seq[idx+1], seq[idx]
    return seq

def create_playlist(name):
    pls = load_playlists()
    if name not in pls:
        pls[name] = []
        save_playlists(pls)

def delete_playlist(name):
    pls = load_playlists()
    if name in pls and name != "默认歌单":
        del pls[name]
        save_playlists(pls)

def play_song(path, start=0.0):
    pygame.mixer.music.load(path)
    pygame.mixer.music.play(start=start)

def pause():
    pygame.mixer.music.pause()

def unpause():
    pygame.mixer.music.unpause()

def seek_to(path, position):
    pygame.mixer.music.stop()
    pygame.mixer.music.load(path)
    pygame.mixer.music.play(start=position)

def stop():
    pygame.mixer.music.stop()

def set_volume(v):
    pygame.mixer.music.set_volume(v)

def is_playing():
    return pygame.mixer.music.get_busy()

def get_duration(path):
    try:
        return MP3(path).info.length
    except:
        return 0