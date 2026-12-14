#!/bin/sh

# bei fehler nicht weitermachen und zugriff auf undefinierte variablen als fehler behandeln
set -eu

step() { printf "\n------------------\n%s\n------------------\n" "$1" && sleep 0.5; }
trim() { sed 's/^[[:blank:]]*//;s/[[:blank:]]*$//'; }
case "${1:-}" in
	"-h"|"--help")
		printf "Ausführung: chmod +x %s && %s [HOSTFILE]\n" "$0" "$0"
		exit 0 ;;
	"") PACE_HOSTFILE="$HOME/.ssh/pace-hosts" ;;
	*)  PACE_HOSTFILE="$1" ;;
esac

if ! [ -f "$PACE_HOSTFILE" ]; then
	printf 'HOSTFILE existiert nicht! Bitte unter ~/.ssh/pace-hosts\nerstellen oder als Argument übergeben!\n'
	exit 1
fi

step ">> Dieses Skript richtet den passwortlosen SSH-Zugang zwischen diesem
>> Gerät und allen Geräten, die in der HOSTFILE stehen, ein. Es sollte
>> auf den Geräten ausgeführt werden, die 'mpiexec' aufrufen werden.
>> Geräte, die eingerichtet werden sollen, müssen vorher das
>> Android-Setup-Skript ausgeführt haben!

>> ACHTUNG: Dieses Skript holt sich die Adressen, Gerätenamen und Usernames
>> automatisch von der HOSTFILE unter ~/.ssh/pace-hosts
>> Dafür muss jede Zeile in diesem Format stehen:
>> {ip} {slots} # {pace-NNN} {username}
>> Die HOSTFILE kann diesem Skript auch als Argument (\$1) übergeben werden!!

>> Fortfahren?"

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

step '>> Das Schlüsselpaar wird unter ~/.ssh/pace_ed25519-{username} generiert'

KEY="$HOME/.ssh/pace_ed25519-$(whoami)" # z.B. pace_ed25519-u0_a231
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh" # permissions richtig setzen
[ -e "$KEY" ] && rm "$KEY" # alte schlüssel löschen
[ -e "$KEY.pub" ] && rm "$KEY.pub"
ssh-keygen -t ed25519 -f "$KEY" -N '' # keypair generieren
chmod 600 "$KEY" # ganz wichtig, persmissions des private keys setzen

step '>> Es wird der Public Key auf allen anderen Geräten der HOSTFILE registriert,
>> die SSH-Config wird ergänzt und es wird die Verbindung getestet...'

IFCONFIG_PARSED="$(ifconfig 2> /dev/null | grep inet | grep -vE "127(.[0-9]+){3}" | sed "s/^ \+//" | cut -d\  -f2 | cut -d: -f2)"
OWN_IP="${IFCONFIG_PARSED:-0.0.0.0}"
PACE_HOSTS="$(cat "$PACE_HOSTFILE" | sed '/^#/d' | grep -v "$OWN_IP\|localhost")" # kommentare, localhost und eigene IP entfernen
OLDIFS="$IFS"
IFS="
" # auf \n splitten anstatt auf space
for LINE in $PACE_HOSTS; do
	IP="$(       printf %s "$LINE" | cut -d# -f1 | trim | cut -d\  -f1)"
	PACE_NAME="$(printf %s "$LINE" | cut -d# -f2 | trim | cut -d\  -f1)"
	USERNAME="$( printf %s "$LINE" | cut -d# -f2 | trim | cut -d\  -f2)" # mit `whoami` ermitteln!!
	CONFIG_STRING="
Host $PACE_NAME $IP
    HostName $IP
    User $USERNAME
    Port 8022
    IdentityFile $KEY
    IdentitiesOnly yes
"
	printf "%s" "$CONFIG_STRING" >> "$HOME"/.ssh/config

	# macht das gleiche wie `ssh-copy-id -i "$KEY.pub" "$USERNAME@$IP"`:
	# https://linuxize.com/post/how-to-setup-passwordless-ssh-login/
	cat "$KEY.pub" | ssh "$PACE_NAME" "mkdir -p ~/.ssh && chmod 700 ~/.ssh && cat >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys"
	step ">> Test von $PACE_NAME
>> Erwartet wird die Ausgabe:
$USERNAME
(Ausgabe von ifconfig)"
	# ssh -o BatchMode=yes "$PACE_NAME" 'whoami && ifconfig 2> /dev/null | grep inet | grep -vE "127(.[0-9]+){3}" | sed "s/^ \+//" | cut -d\  -f2 | cut -d: -f2'
	ssh -o BatchMode=yes "$PACE_NAME" 'whoami && ifconfig'
	sleep 1 # kurz zum schauen
done
IFS="$OLDIFS" # inter-field-seperator wieder herstellen


##### YESSSSSSSSSSSSSSS
# mpirun --prefix /data/data/com.termux/files/usr --oversubscribe -H pace-001 whoami
# although slots dont seem to work properly, but -n works
#####
