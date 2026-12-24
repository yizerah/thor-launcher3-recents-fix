# usage: demo_fixed.sh [shots]   demo.sh for the fixed launcher3: one tap on the files card is enough   top screen is landscape: raw x = 1080 - y, raw y = x
D=/data/local/tmp/rc; E=/dev/input/event6; SH=$1
s(){ sendevent $E $1 $2 $3; }
pos(){ s 3 53 $((1080-$2)); s 3 54 $1; }
down(){ s 3 47 0; s 3 57 $((RANDOM%60000+1)); pos $1 $2; s 3 48 8; s 1 330 1; s 0 0 0; }
move(){ pos $1 $2; s 0 0 0; }
up(){ s 3 47 0; s 3 57 -1; s 1 330 0; s 0 0 0; }
trap up HUP INT TERM
shot(){ [ -n "$SH" ] && screencap -p -d 4630946441858561667 $D/$1.png; }
tap(){ down $1 $2; sleep 0.09; [ -n "$3" ] && shot $3; up; }
right(){ down 560 560; for x in 640 740 860 980 1100 1220 1320 1400 1440; do move $x 560; done; sleep 0.15; move 1441 560; up; }
recents(){ down 960 1078; for y in 1060 1030 990 950 920 900; do move 960 $y; done; sleep 0.5; move 960 899; up; }
wiggle(){ down 960 560; sleep 0.3; exec 3<$D/wiggle.bin 4>$E; n=0
 while [ $n -lt 260 ]; do dd bs=72 count=1 <&3 >&4 2>/dev/null; [ $n = 65 ] && shot d6a; [ $n = 195 ] && shot d6b; n=$((n+1)); done; exec 3<&- 4>&-; sleep 0.3; up; }
log(){ echo "[$(date +%H:%M:%S)] $1 | top0=$(dumpsys activity activities | grep -m1 topResumedActivity | sed 's/.*u0 //;s/}.*//')"; }
I=$(dumpsys activity recents | sed -n '/Visible recent tasks/,$p' | grep 'realActivity=' | grep -n -m1 documentsui | cut -d: -f1)
log "start, files card=$I"
recents; sleep 1.8; shot d1
i=1; while [ $i -lt $I ]; do right; sleep 1.4; i=$((i+1)); done
shot d2; tap 960 520 d3; sleep 2.5; shot d4; log "tapped files once"
input -d 0 keyevent 3; sleep 1.8; shot d5; log "HOME"
input -d 0 keyevent 187; sleep 2.2; shot d6; log "recents again"
dumpsys activity activities | grep -m1 "Task{.*type=recents" | grep -q " visible=true" || { echo "recents not open, stop"; exit 1; }
wiggle; sleep 1.2; shot d6c; tap 960 520; sleep 2; shot d7; log "tapped browser card"
