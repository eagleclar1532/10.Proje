import subprocess
import re


komut_ciktisi = subprocess.run(
    ["netsh", "wlan", "show", "profiles"], capture_output=True
).stdout.decode('latin-1')


profil_isimleri = re.findall("All User Profile     : (.*)\r", komut_ciktisi)


wifi_listesi = []

if len(profil_isimleri) != 0:
    for isim in profil_isimleri:
        
        wifi_profili = {}

        
        profil_bilgisi = subprocess.run(
            ["netsh", "wlan", "show", "profile", isim], capture_output=True
        ).stdout.decode('latin-1')

        if re.search("Security key           : Absent", profil_bilgisi):
            continue
        else:
            
            wifi_profili["ssid"] = isim

            
            profil_bilgisi_sifre = subprocess.run(
                ["netsh", "wlan", "show", "profile", isim, "key=clear"],
                capture_output=True
            ).stdout.decode('latin-1')

            sifre = re.search("Key Content            : (.*)\r", profil_bilgisi_sifre)

            
            if sifre is None:
                wifi_profili["sifre"] = None
            else:
                
                wifi_profili["sifre"] = sifre[1]

            wifi_listesi.append(wifi_profili)


for wifi in wifi_listesi:
    print(wifi)
