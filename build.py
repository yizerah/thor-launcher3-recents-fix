# Builds the fixed launcher3 (Recents) from the APK pulled off the Thor.
# usage: python -I build.py   ->  out/thor-recents.apk, out/thor-recents-install.sh
import hashlib, os, shutil, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = ROOT + '/original/Launcher3QuickStepEX6.apk'
OUT = ROOT + '/out'
WORK = OUT + '/work'
JDK = os.path.expanduser('~/AppData/Local/Android/jdk/jdk-21.0.12.1+1')
DEX = 'classes6.dex'
SMALI = WORK + '/smali/com/android/quickstep/views/TaskView.smali'

Q = 'Lcom/android/quickstep/views/'
KEY = 'Lcom/android/systemui/shared/recents/model/Task$TaskKey;'
RL = 'Lcom/android/launcher3/util/RunnableList;'
SA = 'Lcom/android/launcher3/statemanager/StatefulActivity;'
ANCHOR = f'''    iget v2, v4, {KEY}->displayId:I

    .line 717
    :cond_3e
'''
# A bottom-screen app picked in Recents on the top screen: bring only that app forward and close
# Recents. startActivityFromRecents would swap the top app for the home screen without telling
# the launcher, and never closes Recents if the app is already in front. Once the notification
# shade was pulled down the animation is over and Recents is an ordinary task: send it to the back.
FIX = f'''    iget v2, v4, {KEY}->displayId:I

    invoke-direct {{p0}}, {Q}TaskView;->getRootViewDisplayId()I
    move-result v5
    if-nez v5, :cond_3e
    invoke-virtual {{p0}}, {Q}TaskView;->getRecentsView(){Q}RecentsView;
    move-result-object v5
    iget-object v6, v5, {Q}RecentsView;->mRecentsAnimationController:Lcom/android/quickstep/RecentsAnimationController;
    if-nez v6, :focus
    iget-object v6, p0, {Q}TaskView;->mActivity:{SA}
    instance-of v6, v6, Lcom/android/quickstep/RecentsActivity;
    if-eqz v6, :cond_3e
    :focus
    invoke-static {{}}, Landroid/app/ActivityTaskManager;->getService()Landroid/app/IActivityTaskManager;
    move-result-object v6
    iget v4, v4, {KEY}->id:I
    invoke-interface {{v6, v4}}, Landroid/app/IActivityTaskManager;->setFocusedTask(I)V
    iget-object v6, v5, {Q}RecentsView;->mRecentsAnimationController:Lcom/android/quickstep/RecentsAnimationController;
    if-nez v6, :finish
    iget-object v5, p0, {Q}TaskView;->mActivity:{SA}
    const/4 v6, 0x1
    invoke-virtual {{v5, v6}}, {SA}->moveTaskToBack(Z)Z
    iget-object v4, v0, Lcom/android/launcher3/util/ActivityOptionsWrapper;->onEndCallback:{RL}
    return-object v4
    :finish
    new-instance v4, {RL}
    invoke-direct {{v4}}, {RL}-><init>()V
    invoke-virtual {{v5, v4}}, {Q}RecentsView;->addSideTaskLaunchCallback({RL})V
    invoke-virtual {{v5, v3, v1}}, {Q}RecentsView;->finishRecentsAnimation(ZLjava/lang/Runnable;)V
    return-object v4

    .line 717
    :cond_3e
'''


def smali(tool, *args):
    subprocess.run([JDK + '/bin/java.exe', '-cp', ROOT + '/tools/smali/*', f'com.android.tools.smali.{tool}.Main', *args], check=True)


shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(WORK)
src = zipfile.ZipFile(SRC)
src.extract(DEX, WORK)
smali('baksmali', 'd', '-a', '33', '-o', WORK + '/smali', WORK + '/' + DEX)
code = open(SMALI, encoding='utf-8').read()
assert code.count(ANCHOR) == 1
open(SMALI, 'w', encoding='utf-8', newline='\n').write(code.replace(ANCHOR, FIX))
smali('smali', 'a', '-a', '33', '-o', WORK + '/new.dex', WORK + '/smali')

with zipfile.ZipFile(WORK + '/unsigned.apk', 'w') as dst:
    for i in src.infolist():
        if i.filename.startswith('META-INF/') and i.filename.endswith(('.SF', '.RSA', '.MF')):
            continue
        info = zipfile.ZipInfo(i.filename, i.date_time)
        info.compress_type, info.external_attr = i.compress_type, i.external_attr
        dst.writestr(info, open(WORK + '/new.dex', 'rb').read() if i.filename == DEX else src.read(i))
    for f in ('tools/promote.sh', 'LICENSE', 'NOTICE'):
        dst.write(f'{ROOT}/{f}', 'assets/' + os.path.basename(f), zipfile.ZIP_DEFLATED)

subprocess.run([sys.executable, '-I', os.path.expanduser('~/Desktop/git/thor/0tools/sign-apk.py'), WORK + '/unsigned.apk', OUT + '/thor-recents.apk'], check=True)
sha = hashlib.sha256(open(OUT + '/thor-recents.apk', 'rb').read()).hexdigest()
script = open(ROOT + '/tools/thor-recents-install.sh', encoding='utf-8').read()
assert script.count('@SHA256@') == 1
script = script.replace('@SHA256@', sha)
assert len(script) <= 255  # the Thor's root service cuts off the rest
open(OUT + '/thor-recents-install.sh', 'w', encoding='utf-8', newline='\n').write(script)
