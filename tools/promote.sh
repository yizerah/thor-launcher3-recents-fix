#!/system/bin/sh
# usage (root, on device): sh promote.sh start|finish|restore|install
D=/data/local/tmp/thorrecents
N=Launcher3QuickStepEX6
APK=$D/thor-recents.apk
P=com.android.launcher3
SRC=$D/$N
DST=/system_ext/priv-app/$N
STOCK=e0e668434788d5f5de25f0ca659e408c873775e80568e3fb9792b017fef13a6c

drop_cache() { rm -f /data/system/package_cache/*/$N-*; }

check_stock() {
    pm path $P | grep -q "^package:$DST/" && sha256sum $DST/$N.apk | grep -q "^$STOCK" && return
    echo "not the stock app of OTA V1.0.0.492, nothing changed"
    exit 1
}

place_apk() {
    mkdir -p $SRC
    cp $APK $SRC/$N.apk
    # cp reports success even when the disk is full
    cmp $APK $SRC/$N.apk || { echo "copy failed, nothing changed"; exit 1; }
    chown -R root:root $SRC
    chmod 755 $SRC
    chmod 644 $SRC/$N.apk
    chcon -R u:object_r:system_file:s0 $SRC
}

system_up() {
    new=$(pidof system_server)
    [ -n "$new" ] && [ "$new" != "$1" ] && cmd package path android >/dev/null 2>&1
}

mount_over() {
    mkdir -p $D/backup
    cp -p /data/system/urigrants.xml /data/system/packages.xml $D/backup/
    cp -p /data/system/package_cache/*/$N-* $D/backup/
    place_apk
    mount --bind $SRC $DST || { echo "mount failed"; exit 1; }
    drop_cache
}

# $1: system_server pid from before the restart
restart_and_wait() {
    sleep 3
    setprop ctl.restart zygote
    i=0
    while [ $i -lt 48 ]; do
        sleep 5
        system_up "$1" && { sleep 30; system_up "$1" && { drop_cache; echo ok; return 0; }; }
        i=$((i + 1))
    done
    echo "system did not come back, restoring"
    logcat -d -b crash > $D/crash.log
    umount -l $DST
    drop_cache
    reboot
    exit 1
}

case "$1" in
start)
    check_stock
    mount_over
    old=$(pidof system_server)
    : >$D/watch.log
    chmod 644 $D/watch.log
    setsid sh $D/promote.sh watch "$old" </dev/null >$D/watch.log 2>&1 &
    echo "mounted, restarting zygote"
    ;;
watch)
    restart_and_wait "$2"
    ;;
finish)
    pm install -r $APK
    drop_cache
    setsid sh -c 'sleep 3; reboot' </dev/null >/dev/null 2>&1 &
    ;;
install)
    setsid sh $D/promote.sh run </dev/null >$D/install.log 2>&1 &
    ;;
run)
    pm install -r $APK && exit 0
    check_stock
    mount_over
    restart_and_wait "$(pidof system_server)"
    pm install -r $APK
    drop_cache
    reboot
    ;;
restore)
    pm uninstall $P 2>&1 | head -1
    umount -l $DST
    drop_cache
    echo "restored, rebooting"
    setsid sh -c 'sleep 3; reboot' </dev/null >/dev/null 2>&1 &
    ;;
esac
