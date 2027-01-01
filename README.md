# Thor Launcher3 Recents Bug Fix

An **unofficial** fix for the AYN Thor's system Recents screen (Launcher3 Quickstep, Android 13). It is not affiliated with AYN or Google.

The Android 13 Launcher3 was not designed to support dual-screen handheld devices. Although AYN has modified some of the code to enable dual-screen support, several bugs still persist.

It only changes the Thor's own Recents app. The changed methods are listed in [NOTICE](NOTICE).

> [!CAUTION]
> - Only tested on AYN Thor (OTA V1.0.0.492). The installer stops without changing anything if the stock app is a different one.
> - The home gesture and Recents are part of this app. If it breaks, neither works until you revert.
> - [Revert to the stock app](#reverting) before installing a Thor firmware update.
> - Don't delete or disable the original app in `/system_ext`, and don't uninstall it with `--user 0`.
> - The script is supposed to restore the original state if the installation fails. It never failed in my tests, so I can't promise the recovery works.

## Bugs

[![Tapping the Files card does nothing, and the browser card then shows the home screen](img/bug.gif)](img/bug.mp4)

| Bugs | Why it happens in the stock code |
|---|---|
| Tapping the card of an app that is already open on the bottom screen does nothing<br>**Fixed:** Recents closes and the app on the top screen stays | Recents on the top screen waits for the system to report that the app has come to the front. An app that is already in front never triggers that, and the code that closes Recents directly only works on the bottom screen |
| After that, the top app's card turns transparent, shows the home screen behind it, and opens the home screen when tapped<br>**Fixed:** The card looks normal and opens its app | To open the bottom-screen app, the system also brings the home screen to the front on the top screen, and doesn't tell the Recents app. Recents still thinks the top app is running, so it leaves its card see-through to show the live app |
| Tapping a bottom-screen app's card after opening the notification shade in Recents puts the home screen over the app on the top screen<br>**Fixed:** The app on the top screen stays | Opening the shade ends the transition into Recents. After that, the system brings the home screen to the front as above, or, if Quickstep is the home app, Recents forgets which app it was opened from |
| After the Recents app restarts, it can show an extra blank card with the home screen behind it, or the top app inside a bottom-screen app's card<br>**Fixed:** No extra card, and every card shows its own app | After a restart, Recents asks the system which apps are open and takes the first one for the top screen's app. The system often lists the bottom screen's app first |
| While a picture-in-picture window is open, a bottom-screen app's card can show the home screen instead of the app<br>**Fixed:** The card shows its own app | Recents takes the picture-in-picture window for the top screen's app, then leaves that window out. The bottom-screen app is next in its list, so it is taken for the top one |
| Swiping sideways along the bottom edge of the top screen can pull a bottom-screen app up onto it<br>**Fixed:** It switches to the previous app on the top screen | The swipe opens the next card on the top screen without checking which screen its app is on |
| Pressing Recents twice doesn't go back to the previous app on the top screen if you used a bottom-screen app in between<br>**Fixed:** It goes back to the previous app on the top screen | The second press picks the next card without checking which screen its app is on |
| When the app on the top screen is in portrait, tapping a card in Recents can do nothing<br>**Fixed:** The card opens its app | Recents is always drawn in landscape, so touches have to be turned to match. The stock code ignores that the touch may already be turned, and assumes a fixed direction for Recents instead of the real one |
| With Quickstep as the home app, using Recents with the Thor held upside down can stack the cards vertically, over the buttons<br>**Fixed:** The cards are side by side | The layout code treats upside down like a quarter turn, which needs a vertical layout |
| The controller does nothing in Recents when it was opened from an app<br>**Fixed:** The d-pad and the left stick move between the cards and the buttons below them. A, Y and Start open the card, X closes it and B works as the Back button. [One of the two builds](#if-another-app-controls-recents) leaves this out | The stock code has controller support for Recents, so this should have worked. However, the d-pad and the stick are taken for touches and dropped. The buttons are reported as already handled, so Android doesn't turn them into the keys Recents understands |
| Turning dark mode on or off can crash the Recents app<br>**Fixed:** It keeps running | When its screen is recreated, Recents stops listening for the screen turning off. Only the bottom screen ever started listening, so on the top screen this is an error |

### Known issues

- If a bottom-screen app closes while Recents is open, tapping its card only closes Recents. Open Recents again and tap it once more.
- If Quickstep is your home app, a bottom-screen app's card can still slide in while you swipe sideways from the home screen. It goes away when you let go.
- If opening an app from Recents rotates the top screen, the first tap can sometimes take you back to Recents. Tap the card again.
- If Quickstep is your home app, Recents has display glitches when you hold the Thor upside down. Its layout on the Thor is always the normal landscape one, but the stock code still reacts to the device being turned:
  - The top app's picture is drawn in the wrong place while you swipe up, and its card then shows the wallpaper. The stock code miscalculates the position when the app is upside down compared to Recents.
  - The cards next to the middle one blink each time you turn the device with Recents open. The stock code hides them for a moment to rearrange them, although nothing moves on the Thor.

## Installation

### First-time install

> [!WARNING]
> ### This runs as root and can brick your device
>
> **Installing this runs a script as root that modifies a system app.** If something goes wrong, your Thor may get stuck in a boot loop or never boot again.
>
> - There is no warranty and no guarantee you can recover.
> - Back up your saves and files first.
>
> **You are fully responsible for whatever happens when you install it.**

The installer uses the "Run script as Root" option built into the Thor's settings.

#### 1. Copy the files

Put the two files of the build you want in the **`Download/`** folder on internal storage.

| Build | Files |
|---|---|
| Every fix | `thor-recents.apk`<br>`thor-recents-install.sh` |
| Every fix except the controller one, for [apps that control Recents themselves](#if-another-app-controls-recents) | `thor-recents-no-controller.apk`<br>`thor-recents-no-controller-install.sh` |

**The file names and location must match exactly, and both files must come from the same release.** The script only installs the exact APK it was released with.

#### 2. Close running apps

Save your progress and close any running games and apps.

#### 3. Run the script

Go to Settings → Thor settings → **Run script as Root**, then select the `-install.sh` file you copied and run it. Make sure `Force SeLinux` is off (the default).

#### 4. Wait for the restart and the reboot

1. The screen restarts first. **Don't touch the device after this.**
2. About a minute after you ran the script, the device reboots by itself.

If nothing happens at all, check these:

- `Force SeLinux` is off.
- Internal storage has at least 1 GB free.
- Your Thor is on OTA V1.0.0.492. The script doesn't touch any other version of the stock app.
- The APK and the script are from the same build and release. Delete both files from `Download/` before you download them again, so the names stay exact.

### If another app controls Recents

Apps such as Wayfinder control Recents with the controller themselves and may not let you turn that off. To keep the two from getting in each other's way, there is a second build, `thor-recents-no-controller.apk`. It has every fix except the controller one and leaves the controller as it is in the stock app.

You can install it from the start with its own script. If you already have one of the builds, just open the APK of the other one on the Thor to switch. It doesn't reboot.

### Updating

After the first-time install, just open the new APK of the build you use. Or replace **both** files in `Download/` with the new release and run the script again. It doesn't reboot.

## Reverting

1. Go to Settings → Apps → See all apps, tap `⋮` in the top right, choose `Show system`, then open **Quickstep**.
2. On the app info screen, tap `⋮` in the top right → **Uninstall updates**, and confirm.

> [!NOTE]
> To install it again, start over from [First-time install](#first-time-install). Just opening the APK won't install it over the stock app.

<details>
<summary>Tools</summary>

| File | What it does |
|---|---|
| `build.py` | Builds `out/thor-recents.apk`, `out/thor-recents-no-controller.apk` and an install script for each from `original/`. The stock APK, the smali jars and the signing script aren't included here. |
| `tools/thor-recents-install.sh` | A one-liner that starts the install without a PC. It checks the APK's SHA-224, which `build.py` fills in along with the file name, then extracts `promote.sh` from the APK and runs it. |
| `tools/promote.sh` | Runs as root on the device: `install`, `start`, `finish`, `restore`. |
| `demo/` | Replays the taps used to record the bug (`demo.sh`) and the fix (`demo_fixed.sh`). |

</details>

## License

[Apache License 2.0](LICENSE) for the files in this repository. It doesn't cover the Recents app inside the APKs, which is AYN's modified version of [AOSP Launcher3](https://android.googlesource.com/platform/packages/apps/Launcher3/) (Apache License 2.0) with these fixes added. See [NOTICE](NOTICE).
