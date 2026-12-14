#!/bin/sh

# bei fehler nicht weitermachen und zugriff auf undefinierte variablen als fehler behandeln
set -eu

step() { printf "\n------------------\n%s\n------------------\n" "$1" && sleep 0.5; }
case "${1:-}" in
	"-h"|"--help")
		printf "Ausführung: chmod +x %s && %s\n" "$0" "$0"
		exit 0 ;;
	*) ;;
esac

step '>> NICHT FÜR EINE ENTWICKLUNGSUMGEBUNG GEDACHT
>> Dieses Skript richtet ein Android-Endgerät ein und sollte nur auf einer frischen Termux-Installation ausgeführt werden, fortfahren?'

# prüfen, ob der erste charakter der eingabe 'y' ist
# bei 'n' abbrechen, in jedem anderen fall wiederholen
while true; do
	printf '>> [y/n]: ' && read -r ANSWER
	ANSWER=$(printf '%s' "$ANSWER" | tr '[:upper:]' '[:lower:]')
	case "$(printf '%s' "$ANSWER" | cut -b1)" in
		y) break ;;
		n) printf '>> Dann nicht :(\n' && exit 2 ;;
		*) printf '>> Falsche Eingabe\n' ;;
	esac
done

step '>> Nun bitte einen sinnvollen Mirror einstellen...' && sleep 2
termux-change-repo

step '>> Repositories und Pakete werden erneuert...'
pkg update && pkg upgrade -y

step '>> Dependencies werden installiert...
>> Das kann SEHR lange dauern, besonders auf alten Geräten, hab Geduld'
pkg install -y python python-pip openmpi termux-exec openssh libandroid-execinfo clang htop python-numpy python-pillow git
pip install openmpi mpi4py==4.1.2

step '>> Ein Test der Installation wird ausgeführt...
>> Das zu erwartende Ergebnis (Reihenfolge ist egal):
Rang 0
Rang 1'
printf '>> Tatsächliches Ergebnis:\n'
mpiexec --oversubscribe -n 2 python -c 'from mpi4py import MPI; print("Rang", MPI.COMM_WORLD.Get_rank())'

step '>> Startup-Konfiguration wird eingerichtet...'
sshd
termux-wake-lock
printf 'sshd
termux-wake-lock
' >> "$HOME"/.bash_profile

step '>> Die PACE-Repository wird in ~/pace geklont...'
git clone https://github.com/throwaway-nolsh/pace ~/pace

step '>> Zuletzt bitte das Passwort "pace" eingeben oder irgendwo dokumentieren...'
passwd
