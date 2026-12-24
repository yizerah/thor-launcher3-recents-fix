D=/data/local/tmp/thorrecents;mkdir -p $D;cd $D;A=thor-recents.apk;cp /sdcard/Download/$A .&&sha256sum $A|grep -q ^@SHA256@&&unzip -p $A assets/promote.sh>promote.sh&&sh promote.sh install
