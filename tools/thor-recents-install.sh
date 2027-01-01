D=/data/local/tmp/thorrecents;mkdir -p $D;cd $D;A=thor-recents.apk;P=promote.sh;cp /sdcard/Download/@APK@ $A&&sha224sum $A|grep -q ^@SHA224@&&unzip -qoj $A assets/$P&&sh $P install
