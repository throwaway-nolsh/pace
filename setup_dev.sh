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

step ">> NICHT FÜR DIE ANDROID GERÄTE GEDACHT
>> Dieses Skript richtet die Entwicklungsumgebung im Verzeichnis
>> $PWD
>> ein, fortfahren?"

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

step '>> Dependencies werden installiert...'
if [ -x "$(command -v apt)" ]; then
	# sudo apt update && sudo apt install -y python3 python3-venv openmpi-bin openmpi-common libopenmpi-dev net-tools
	sudo apt update && sudo apt install -y python3 python3-venv python3-tk net-tools
elif [ -x "$(command -v xbps-install)" ]; then
	sudo xbps-install -S -y python3 python3-virtualenv python3-tkinter net-tools
else
	step '>> Dependencies konnten nicht installiert werden!'
fi

step '>> Verzeichnis ~/pace wird mit Virtual Environment eingerichtet...'
PACE_DIR="$HOME/pace_github"
mkdir -p "$PACE_DIR"
python3 -m venv "$PACE_DIR"/.venv
. "$PACE_DIR"/.venv/bin/activate
"$PACE_DIR"/.venv/bin/python -m pip install openmpi==5.0.11 mpi4py==4.1.2 matplotlib==3.11.2 numpy==2.5.5 pillow==13.0.0

step '>> Ein Test der Installation wird ausgeführt...
>> Das zu erwartende Ergebnis (Reihenfolge ist egal):
Rang 0
Rang 1'
printf '>> Tatsächliches Ergebnis:\n'
mpiexec --oversubscribe -n 2 "$PACE_DIR"/.venv/bin/python -c 'from mpi4py import MPI; print("Rang", MPI.COMM_WORLD.Get_rank())'

step '>> Da OpenMPI im Virtual Environment installiert wurde,
>> muss vor dem Entwickeln das Kommando
. ~/pace/.venv/bin/activate
>> ausgeführt werden, um in das Venv zu kommen.'
