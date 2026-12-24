am start --display 0 -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -n com.sec.android.app.sbrowser/.SBrowserMainActivity >/dev/null 2>&1; sleep 1.5
dumpsys activity activities | grep topResumedActivity | sed 's/.*u0 //;s/}.*//'
dumpsys activity recents | sed -n '/Visible recent tasks/,$p' | grep realActivity | head -3
