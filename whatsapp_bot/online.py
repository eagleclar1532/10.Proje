# whatsapp_auto_controlled.py
import time
import threading
import signal
import sys

import pyautogui
import pyperclip
import keyboard  # keyboard module used for 'd', 'r', 'q' hotkeys

# ---------- AYARLAR ----------
messages = [
    "DENEME123"
]
repeat_each_message = 20
delay_between_messages = 0.2
initial_delay = 8  # script çalışınca bu kadar saniye bekle

# -----------------------------

# Kontrol event'leri
pause_event = threading.Event()     # set => paused
restart_event = threading.Event()   # set => restart requested
stop_program = threading.Event()    # set => exit program

# Başlangıçta duraklama yok
pause_event.clear()
restart_event.clear()
stop_program.clear()

def sigint_handler(signum, frame):
    """
    Ctrl+C (SIGINT) geldiğinde programı kapatmak yerine duraklat.
    İlk Ctrl+C => pause, tekrar Ctrl+C => yine pause (idempotent).
    """
    if not pause_event.is_set():
        pause_event.set()
        print("\n[!] Ctrl+C algılandı — otomatik yazma DURAKLATILDI. (D tuşu ile devam, R ile yeniden başlat)")
    else:
        # zaten duraklıyorsa yine aynı şekilde bırak
        print("\n[!] Zaten duraklatılmış durumda.")

# SIGINT'i yakala ve varsayılan davranışı engelle
signal.signal(signal.SIGINT, sigint_handler)

def on_resume(e=None):
    if pause_event.is_set():
        pause_event.clear()
        print("[>] 'd' tuşuna basıldı — devam ediliyor.")
    else:
        print("[>] 'd' tuşu basıldı ama zaten devam ediyorsun.")

def on_restart(e=None):
    restart_event.set()
    # Eğer duraktaysa yeniden başlatma ile devam etmesini isteyebiliriz:
    if pause_event.is_set():
        pause_event.clear()
    print("[>] 'r' tuşuna basıldı — yeniden başlatma isteniyor.")

def on_quit(e=None):
    print("[!] 'q' tuşuna basıldı — program kapanıyor.")
    stop_program.set()
    # Eğer pause altında ise devam ettir ki thread düzgün bitsin
    pause_event.clear()
    restart_event.set()

# Kısayolları ayarla
keyboard.on_press_key('d', lambda e: on_resume(e))
keyboard.on_press_key('r', lambda e: on_restart(e))
keyboard.on_press_key('q', lambda e: on_quit(e))

def sender_loop():
    """
    Mesajları gönderme döngüsü. restart_event tetiklenirse en başa döner.
    pause_event tetiklenirse bekler.
    stop_program tetiklenirse düzgün şekilde çıkar.
    """
    try:
        while not stop_program.is_set():
            print(f"[i] {initial_delay} saniye içinde WhatsApp sohbet penceresini etkinleştir (sohbet açık olmalı).")
            # Başlangıç beklemesi
            for _ in range(int(initial_delay * 10)):
                if stop_program.is_set():
                    return
                time.sleep(0.1)

            idx_message = 0
            total_messages = len(messages)
            # Dış loop: mesaj listesi üzerinde gezinme
            while idx_message < total_messages and not stop_program.is_set():
                # Eğer restart istenmişse başa dön
                if restart_event.is_set():
                    restart_event.clear()
                    print("[i] Yeniden başlatılıyor — en baştan gönderim yapılacak.")
                    idx_message = 0
                    continue

                # Pause kontrolü: pause event set ise bekle
                if pause_event.is_set():
                    # Döngüde sürekli kontrol, 'd' ile temizlenecek
                    print("[i] Duraklatıldı. 'd' ile devam edebilirsin, 'r' ile yeniden başlat, 'q' ile çık.")
                    # bloklayıcı bekleme yerine kısa aralıklarla bekle
                    while pause_event.is_set() and not stop_program.is_set() and not restart_event.is_set():
                        time.sleep(0.2)
                    # döngeye devam et (ya resume ya restart ya stop)
                    continue

                msg = messages[idx_message]
                for rep in range(repeat_each_message):
                    # tekrar öncesinde pause/restart/stop kontrolü
                    if stop_program.is_set() or restart_event.is_set() or pause_event.is_set():
                        break

                    # Türkçe karakter güvenli yapıştırma:
                    pyperclip.copy(msg)
                    try:
                        # yapıştır ve enter
                        pyautogui.hotkey('ctrl', 'v')
                        time.sleep(0.05)
                        pyautogui.press('enter')
                        print(f"[Gönderildi] ({idx_message+1}/{total_messages}) {msg}")
                    except Exception as e:
                        print("[!] Mesaj gönderilirken hata:", e)
                        # hata durumunda bekleyip devam edelim
                    # bekleme arası (güvenlik)
                    for _ in range(int(delay_between_messages * 10)):
                        if pause_event.is_set() or restart_event.is_set() or stop_program.is_set():
                            break
                        time.sleep(0.1)

                # eğer restart istenmediyse bir sonraki mesaja geç
                if restart_event.is_set():
                    continue
                idx_message += 1

            # Mesaj listesi tamamlandı
            if not stop_program.is_set():
                print("[✓] Tüm mesajlar gönderildi. Bekliyorum: 'r' ile yeniden başlat, 'q' ile çık.")
                # bekle; kullanıcı 'r' ile yeniden başlatana kadar bekle (veya q)
                while not restart_event.is_set() and not stop_program.is_set():
                    time.sleep(0.5)
                # döngü başa dönecek ve restart_event temizlenecek
                continue

    except Exception as exc:
        print("[!] Beklenmeyen hata:", exc)
    finally:
        print("[i] Gönderici döngüsü sonlandı.")

if __name__ == "__main__":
    print("=== WhatsApp otomatik yazma (kontrollü) ===")
    print("Kısayollar: Ctrl+C -> DURAKLAT, d -> DEVAM, r -> YENİDEN BAŞLAT, q -> ÇIKIŞ")
    # Gönderici iş parçacığını başlat
    sender_thread = threading.Thread(target=sender_loop, daemon=True)
    sender_thread.start()

    try:
        # Ana thread burada bekler; kullanıcı kısayolları ile kontrol edecek
        while sender_thread.is_alive() and not stop_program.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        # Bu nokta normalde gelmemeli çünkü SIGINT'e özel handler koyduk,
        # ama ekstra güvenlik için yakalaq
        print("\n[!] KeyboardInterrupt yakalandı — çıkılıyor.")
        stop_program.set()
    finally:
        print("[i] Program kapanıyor...")
        # cleanup: keyboard hook'ları temizle
        try:
            keyboard.unhook_all()
        except:
            pass
        sys.exit(0)
