#!/bin/sh

step() { printf "\n------------------\n%s\n------------------\n" "$1" && sleep 0.5; }

help() {
	echo \
"Ausführung: chmod +x $0 && $0 [-h|-n] PROGRAMM
Optionale Argumente:
	-h | --help		Diesen Hilfstext anzeigen
	-n | --no-run		Nur die Repo auf den Geräten der Hostfile
				pullen, nichts sonst ausführen
Alle weiteren Argumente werden als Kommando an \`mpirun\` übergeben."
}

case "$1" in
	--no-run|-n) NORUN=1 && shift ;;
	--help|-h) help && exit 0 ;;
	'') printf "Programm zum ausführen oder ein Argument wird benötigt!\n" && help && exit 1 ;;
	*) ;;
esac

step '>> Es wird geprüft, ob alle verbundenen Geräte auf dem neuesten Commit sind...'

IFCONFIG_PARSED="$(ifconfig 2> /dev/null | grep inet | grep -vE "127(.[0-9]+){3}" | sed "s/^ \+//" | cut -d\  -f2 | cut -d: -f2)"
OWN_IP="${IFCONFIG_PARSED:-0.0.0.0}"
GIT_DIR="$(git rev-parse --show-toplevel)"
PACE_HOSTS="$(cat "$GIT_DIR/pace-hosts" | sed '/^#/d' | grep -v "$OWN_IP\|localhost")"
EXPECTED_COMMIT="$(git rev-parse '@{upstream}')"

for HOST in $PACE_HOSTS; do
	HOST="${HOST%% *}"
	printf '>> %s: ' "$HOST"
	HOST_COMMIT=$(ssh -o BatchMode=yes -o ConnectTimeout=10 "$HOST" \
			sh <<-'REMOTE'
				set -e
				cd ~/pace && git pull > /dev/null 2>&1
				COMMIT=$(git rev-parse HEAD)
				[ "$COMMIT" = "$(git rev-parse '@{upstream}')" ] && printf %"s\n" "$COMMIT"
			REMOTE
	)
	[ -z "$HOST_COMMIT" ] && printf '✘ Fehler beim updaten der Repository!\n' && exit 1
	if [ "$HOST_COMMIT" = "$EXPECTED_COMMIT" ]; then
		printf '✔ Auf einem passenden Commit\n'
		EXPECTED_COMMIT=$HOST_COMMIT
	else
		printf '✘ Auf einem falschen Commit!
Hast du selbst "git pull" vergessen?\n'
		exit 1
	fi
done

[ -n "$NORUN" ] && printf '>> Geplanter Abbruch...\n' && exit 0

step '>> Alle Geräte sind auf dem neuesten Stand!
>> Versuche jetzt, per mpirun den übergebenen Befehl auszuführen...'

# exec mpirun -mca btl_tcp_disable_family 6 --hostfile pace-hosts --prefix / --bind-to none "$@"
exec mpirun -mca btl_tcp_disable_family 6 --hostfile pace-hosts --prefix / --bind-to none python 'pace/src/fractal/main.py'
