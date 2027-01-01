# Builds the fixed launcher3 (Recents) from the APK pulled off the Thor.
# usage: python -I build.py   ->  out/thor-recents.apk, out/thor-recents-no-controller.apk and an install script for each
import hashlib, os, shutil, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC = ROOT + '/original/Launcher3QuickStepEX6.apk'
OUT = ROOT + '/out'
WORK = OUT + '/work'
JDK = os.path.expanduser('~/AppData/Local/Android/jdk/jdk-21.0.12.1+1')
DEX = 'classes6.dex'
SMALI = WORK + '/smali/com/android/quickstep/'

Q = 'Lcom/android/quickstep/views/'
RV = Q + 'RecentsView;'
RA = 'Lcom/android/quickstep/RecentsActivity;'
TI = 'Landroid/app/ActivityManager$RunningTaskInfo;'
TT = 'Lcom/android/quickstep/TopTaskTracker;'
AH = 'Lcom/android/quickstep/AbsSwipeUpHandler;'
KEY = 'Lcom/android/systemui/shared/recents/model/Task$TaskKey;'
RL = 'Lcom/android/launcher3/util/RunnableList;'
SA = 'Lcom/android/launcher3/statemanager/StatefulActivity;'
FV = 'Lcom/android/launcher3/AbstractFloatingView;'
LAUNCH = f'''    iget v2, v4, {KEY}->displayId:I

    .line 717
    :cond_3e
'''
# A bottom-screen app picked in Recents on the top screen: bring only that app forward and close
# Recents. startActivityFromRecents would swap the top app for the home screen without telling
# the launcher, and never closes Recents if the app is already in front. Once the notification
# shade was pulled down the animation is over and Recents is an ordinary task: send it to the back.
# If Recents is part of the home screen instead, first reopen the app it was opened from. The picked
# app must get the focus last.
LAUNCH_FIX = f'''    iget v2, v4, {KEY}->displayId:I

    invoke-direct {{p0}}, {Q}TaskView;->getRootViewDisplayId()I
    move-result v5
    if-nez v5, :cond_3e
    invoke-virtual {{p0}}, {Q}TaskView;->getRecentsView(){Q}RecentsView;
    move-result-object v5
    iget-object v6, v5, {Q}RecentsView;->mRecentsAnimationController:Lcom/android/quickstep/RecentsAnimationController;
    if-nez v6, :focus
    iget-object v6, p0, {Q}TaskView;->mActivity:{SA}
    instance-of v6, v6, {RA}
    if-nez v6, :focus
    iget v6, v5, {RV}->mLastTaskId:I
    invoke-virtual {{v5, v6}}, {RV}->getTaskViewByTaskId(I){Q}TaskView;
    move-result-object v6
    if-eqz v6, :cond_3e
    if-eq v6, p0, :cond_3e
    invoke-virtual {{v6}}, {Q}TaskView;->launchTaskAnimated(){RL}
    move-result-object v5
    invoke-static {{}}, Landroid/app/ActivityTaskManager;->getService()Landroid/app/IActivityTaskManager;
    move-result-object v6
    iget v4, v4, {KEY}->id:I
    invoke-interface {{v6, v4}}, Landroid/app/IActivityTaskManager;->setFocusedTask(I)V
    return-object v5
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
# mLastTaskId is the app Recents was opened from, kept after the animation ends until Recents closes.
RUNNING = '''.field protected mRunningTaskViewId:I
'''
ENDED = '''    .line 5186
    const/4 v0, -0x1
'''
ENDED_FIX = f'''    invoke-virtual {{p0}}, {RV}->getTaskIdsForRunningTaskView()[I
    move-result-object v0
    const/4 v1, 0x0
    aget v0, v0, v1
    if-ltz v0, :ended
    iput v0, p0, {RV}->mLastTaskId:I
    :ended
{ENDED}'''
RESET = '''    .line 2224
    const/4 v1, 0x0
'''
RESET_FIX = f'''    iput v0, p0, {RV}->mLastTaskId:I
{RESET}'''
# The launcher takes the first task for the top screen's app. If its list has a bottom-screen app
# first, ask the system instead and put the top screen's app first in the answer. p1, false until
# then, marks that the system was asked.
TOP = f'''    new-instance v1, {TT[:-1]}$$ExternalSyntheticLambda3;

    invoke-direct {{v1, p0, p2}}, {TT[:-1]}$$ExternalSyntheticLambda3;-><init>({TT}Z)V

    invoke-virtual {{v0, v1}}, Ljava/util/ArrayList;->removeIf(Ljava/util/function/Predicate;)Z
'''
TOP_FIX = f'''    :filter
{TOP}
    const/4 v1, 0x0
    :next
    invoke-virtual {{v0}}, Ljava/util/ArrayList;->size()I
    move-result v2
    if-ge v1, v2, :ask
    invoke-virtual {{v0, v1}}, Ljava/util/ArrayList;->get(I)Ljava/lang/Object;
    move-result-object v2
    check-cast v2, {TI}
    iget v2, v2, {TI}->displayId:I
    if-eqz v2, :found
    add-int/lit8 v1, v1, 0x1
    goto :next
    :found
    if-eqz v1, :ordered
    if-eqz p1, :ask
    invoke-virtual {{v0, v1}}, Ljava/util/ArrayList;->remove(I)Ljava/lang/Object;
    move-result-object v2
    const/4 v1, 0x0
    invoke-virtual {{v0, v1, v2}}, Ljava/util/ArrayList;->add(ILjava/lang/Object;)V
    goto :ordered
    :ask
    if-nez p1, :ordered
    const/4 p1, 0x1
    new-instance v0, {TT[:-1]}$$ExternalSyntheticLambda2;
    invoke-direct {{v0}}, {TT[:-1]}$$ExternalSyntheticLambda2;-><init>()V
    const-string v1, "getCachedTopTask.false"
    invoke-static {{v1, v0}}, Lcom/android/launcher3/util/TraceHelper;->allowIpcs(Ljava/lang/String;Ljava/util/function/Supplier;)Ljava/lang/Object;
    move-result-object v0
    check-cast v0, [{TI}
    invoke-static {{v0}}, Ljava/util/Arrays;->asList([Ljava/lang/Object;)Ljava/util/List;
    move-result-object v1
    new-instance v0, Ljava/util/ArrayList;
    invoke-direct {{v0, v1}}, Ljava/util/ArrayList;-><init>(Ljava/util/Collection;)V
    goto :filter
    :ordered
'''
# A second press of Recents or a sideways swipe on the top screen skips the bottom screen's apps.
# topScreenTask(index, step) returns the index of the first card from index on that isn't one of
# them, or -1. On the bottom screen it returns index unchanged.
STEP = '''    add-int/lit8 v0, v0, 0x1

'''
NEXT = f'''    invoke-virtual {{p0, v0}}, {RV}->getTaskViewAt(I){Q}TaskView;

    move-result-object v0

    return-object v0
.end method
'''
NEXT_FIX = f'''    const/4 v1, 0x1
    invoke-virtual {{p0, v0, v1}}, {RV}->topScreenTask(II)I
    move-result v0

{NEXT}
.method public topScreenTask(II)I
    .registers 5
    invoke-virtual {{p0}}, {RV}->getDisplay()Landroid/view/Display;
    move-result-object v0
    if-eqz v0, :found
    invoke-virtual {{v0}}, Landroid/view/Display;->getDisplayId()I
    move-result v0
    if-nez v0, :found
    :next
    invoke-virtual {{p0, p1}}, {RV}->getTaskViewAt(I){Q}TaskView;
    move-result-object v0
    if-eqz v0, :none
    invoke-virtual {{v0}}, {Q}TaskView;->getTask()Lcom/android/systemui/shared/recents/model/Task;
    move-result-object v0
    if-eqz v0, :found
    iget-object v0, v0, Lcom/android/systemui/shared/recents/model/Task;->key:{KEY}
    iget v0, v0, {KEY}->displayId:I
    if-lez v0, :found
    add-int/2addr p1, p2
    goto :next
    :none
    const/4 p1, -0x1
    :found
    return p1
.end method
'''
HOME_SWIPE = f'''    const/4 v1, 0x0

    invoke-virtual {{v0, v1}}, {RV}->getTaskViewAt(I){Q}TaskView;
'''
HOME_SWIPE_FIX = f'''    const/4 v1, 0x0
    const/4 v2, 0x1
    invoke-virtual {{v0, v1, v2}}, {RV}->topScreenTask(II)I
    move-result v1
    invoke-virtual {{v0, v1}}, {RV}->getTaskViewAt(I){Q}TaskView;
'''
NEXT_REGS = f'''.method public getNextTaskView(){Q}TaskView;
    .registers 2
'''
FIRST = f'''    const/4 v1, 0x0

    invoke-virtual {{p1, v1}}, {RV}->getTaskViewAt(I){Q}TaskView;
'''
FIRST_FIX = f'''    invoke-virtual {{p1}}, {RV}->getNextTaskView(){Q}TaskView;
'''
# A swipe that continues the last one starts from the page that one reached, not the running task.
CONTINUING = '''.field private mContinuingLastGesture:Z
'''
START = f'''    invoke-direct {{p0, v0}}, {AH}->updateSysUiFlags(F)V

    .line 657
'''
START_FIX = START + f'''    iget-object v0, p0, {AH}->mRecentsView:{RV}
    invoke-virtual {{v0}}, {RV}->getNextPage()I
    move-result v0
    iput v0, p0, {AH}->mStartPage:I
'''
SWIPE = '''.method private isScrollingToNewTask()Z
    .registers 5
'''
SWIPE_AT = f'''    :cond_6
    invoke-virtual {{p0}}, {AH}->hasTargets()Z

    move-result v0

    const/4 v2, 0x1
'''
SWIPE_FIX = f'''    :cond_6
    invoke-virtual {{v0}}, {RV}->getNextPage()I
    move-result v2
    iget v3, p0, {AH}->mStartPage:I
    iget-boolean v4, p0, {AH}->mContinuingLastGesture:Z
    if-nez v4, :started
    invoke-virtual {{v0}}, {RV}->getRunningTaskIndex()I
    move-result v3
    :started
    sub-int v4, v2, v3
    invoke-static {{v4}}, Ljava/lang/Integer;->signum(I)I
    move-result v4
    if-eqz v4, :settled
    invoke-virtual {{v0, v2, v4}}, {RV}->topScreenTask(II)I
    move-result v4
    if-gez v4, :snap
    move v4, v3
    :snap
    if-ltz v4, :settled
    if-eq v4, v2, :settled
    invoke-virtual {{v0, v4}}, {RV}->snapToPage(I)Z
    :settled
''' + SWIPE_AT.replace('    :cond_6\n', '')
# Only the bottom screen registers the receiver and sets mTaskAnimationManager.
DESTROY = f'''    iget-object v0, p0, {RA}->mScreenOffReceiver:Landroid/content/BroadcastReceiver;

    invoke-virtual {{p0, v0}}, {RA}->unregisterReceiver(Landroid/content/BroadcastReceiver;)V
'''
DESTROY_FIX = f'''    iget-object v0, p0, {RA}->mTaskAnimationManager:Lcom/android/quickstep/TaskAnimationManager;
    if-eqz v0, :top
{DESTROY}    :top
'''
# Recents can be drawn in another direction than the app under it. Touches on its cards must be
# turned to the direction Recents is really drawn in, not to the panel's fixed one. MotionEvent.applyTransform
# also ignores the rotation already in the event, so it moves the touch elsewhere.
DRAWN = f'''    invoke-virtual {{v0}}, {RV}->getPagedViewOrientedState()Lcom/android/quickstep/util/RecentsOrientedState;

    move-result-object v0

    invoke-virtual {{v0}}, Lcom/android/quickstep/util/RecentsOrientedState;->getRecentsActivityRotation()I

    move-result v0

    invoke-static {{v0}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
'''
DRAWN_FIX = f'''    invoke-virtual {{v0}}, {RV}->getContext()Landroid/content/Context;
    move-result-object v0
    invoke-virtual {{v0}}, Landroid/content/Context;->getDisplay()Landroid/view/Display;
    move-result-object v0
    invoke-virtual {{v0}}, Landroid/view/Display;->getRotation()I
    move-result v0

    invoke-static {{v0}}, Ljava/lang/Integer;->valueOf(I)Ljava/lang/Integer;
'''
TOUCH = 'Landroid/view/MotionEvent;->applyTransform(Landroid/graphics/Matrix;)V\n\n    .line '
TOUCH_FIX = TOUCH.replace('applyTransform', 'transform')
# Recents lays its cards out sideways when the app under it is turned a quarter from it. Upside down isn't,
# so use the normal layout there too.
TURNED = '    if-eq v0, v1, :cond_35\n'
TURNED_FIX = '''    xor-int/2addr v1, v0
    and-int/2addr v1, v3
    if-eqz v1, :cond_35
'''
# A controller's d-pad and left stick arrive as motion events. While Recents is open over an app it takes
# every motion event for a touch, so turn their directions into the arrow keys it already handles.
IP = 'Lcom/android/quickstep/util/InputConsumerProxy;'
PAD_FIELD = '.field private mTouchInProgress:Z\n'
PAD = '''    check-cast v0, Landroid/view/MotionEvent;

    .line 75
'''
PAD_FIX = f'''    check-cast v0, Landroid/view/MotionEvent;

    const/16 v3, 0x10
    invoke-virtual {{v0, v3}}, Landroid/view/MotionEvent;->isFromSource(I)Z
    move-result v3
    if-eqz v3, :touch
    invoke-direct {{p0, v0}}, {IP}->onPadEvent(Landroid/view/MotionEvent;)V
    return v1
    :touch

    .line 75
'''
PAD_KEY = '''# virtual methods
.method public destroy()V
'''
PAD_KEY_FIX = f'''.method private onPadEvent(Landroid/view/MotionEvent;)V
    .registers 5
    const/16 v0, 0xf
    const/4 v1, 0x0
    invoke-static {{p1, v0, v1}}, {IP}->padDirection(Landroid/view/MotionEvent;II)I
    move-result v0
    iget v1, p0, {IP}->mPadX:I
    if-eq v0, v1, :vertical
    iput v0, p0, {IP}->mPadX:I
    const/16 v1, 0x15
    const/16 v2, 0x16
    invoke-direct {{p0, v0, v1, v2}}, {IP}->sendPadKey(III)V
    :vertical
    const/16 v0, 0x10
    const/4 v1, 0x1
    invoke-static {{p1, v0, v1}}, {IP}->padDirection(Landroid/view/MotionEvent;II)I
    move-result v0
    iget v1, p0, {IP}->mPadY:I
    if-eq v0, v1, :done
    iput v0, p0, {IP}->mPadY:I
    const/16 v1, 0x13
    const/16 v2, 0x14
    invoke-direct {{p0, v0, v1, v2}}, {IP}->sendPadKey(III)V
    :done
    return-void
.end method

.method private static padDirection(Landroid/view/MotionEvent;II)I
    .registers 4
    invoke-virtual {{p0, p1}}, Landroid/view/MotionEvent;->getAxisValue(I)F
    move-result v0
    invoke-virtual {{p0, p2}}, Landroid/view/MotionEvent;->getAxisValue(I)F
    move-result p1
    add-float/2addr v0, p1
    add-float/2addr v0, v0
    float-to-int v0, v0
    invoke-static {{v0}}, Ljava/lang/Integer;->signum(I)I
    move-result v0
    return v0
.end method

.method private sendPadKey(III)V
    .registers 6
    if-eqz p1, :done
    iget-boolean v0, p0, {IP}->mTouchInProgress:Z
    if-nez v0, :done
    if-ltz p1, :send
    move p2, p3
    :send
    new-instance v0, Landroid/view/KeyEvent;
    const/4 v1, 0x0
    invoke-direct {{v0, v1, p2}}, Landroid/view/KeyEvent;-><init>(II)V
    invoke-direct {{p0, v0}}, {IP}->onInputConsumerEvent(Landroid/view/InputEvent;)Z
    :done
    return-void
.end method

''' + PAD_KEY
# Android turns gamepad buttons nobody handled into keys such as Back and Delete.
BUTTON = '''    invoke-interface {v0, v2}, Lcom/android/quickstep/InputConsumer;->onKeyEvent(Landroid/view/KeyEvent;)V
'''
BUTTON_FIX = BUTTON + '''    invoke-virtual {v2}, Landroid/view/KeyEvent;->getKeyCode()I
    move-result v0
    invoke-static {v0}, Landroid/view/KeyEvent;->isGamepadButton(I)Z
    move-result v0
    xor-int/lit8 v1, v0, 0x1
'''
# Keys go to the focused view and arrow keys move the focus, as in any window. Start from the card in
# the middle, also after a touch. Ignore key repeats.
OC = 'Lcom/android/quickstep/inputconsumers/OverviewInputConsumer;'
KEY_FIELD = '.field private final mActivity:'
TOUCHED = '''    .line 78
'''
TOUCHED_FIX = f'''    const/4 v0, 0x0
    iput-boolean v0, p0, {OC}->mFocusMoved:Z

''' + TOUCHED
OVERVIEW_KEY = f'''    invoke-virtual {{v0, p1}}, {SA}->dispatchKeyEvent(Landroid/view/KeyEvent;)Z
'''
OVERVIEW_KEY_FIX = f'''    invoke-virtual {{p1}}, Landroid/view/KeyEvent;->getRepeatCount()I
    move-result v1
    if-nez v1, :done
    invoke-direct {{p0}}, {OC}->focusItem()V
''' + OVERVIEW_KEY + f'''    move-result v0
    if-nez v0, :done
    invoke-direct {{p0, p1}}, {OC}->moveFocus(Landroid/view/KeyEvent;)V
    :done
'''
KEY_METHODS = '''.method public onKeyEvent(Landroid/view/KeyEvent;)V
'''
KEY_METHODS_FIX = f'''.method private focusItem()V
    .registers 4
    iget-object v0, p0, {OC}->mActivity:{SA}
    invoke-static {{v0}}, {FV}->getTopOpenView(Lcom/android/launcher3/views/ActivityContext;){FV}
    move-result-object v1
    if-eqz v1, :list
    invoke-virtual {{v1}}, Landroid/view/View;->hasFocus()Z
    move-result v2
    if-eqz v2, :focus
    return-void
    :list
    invoke-virtual {{v0}}, {SA}->getOverviewPanel()Landroid/view/View;
    move-result-object v1
    check-cast v1, {RV}
    iget-boolean v2, p0, {OC}->mFocusMoved:Z
    if-eqz v2, :card
    invoke-virtual {{v0}}, {SA}->getCurrentFocus()Landroid/view/View;
    move-result-object v2
    if-eqz v2, :card
    invoke-virtual {{v1}}, {RV}->hasFocus()Z
    move-result v2
    if-eqz v2, :done
    :card
    const/4 v2, 0x0
    iput-boolean v2, p0, {OC}->mFocusMoved:Z
    invoke-virtual {{v1}}, {RV}->getNextPageTaskView(){Q}TaskView;
    move-result-object v1
    if-eqz v1, :done
    :focus
    invoke-virtual {{v1}}, Landroid/view/View;->requestFocusFromTouch()Z
    :done
    return-void
.end method

.method private moveFocus(Landroid/view/KeyEvent;)V
    .registers 5
    invoke-virtual {{p1}}, Landroid/view/KeyEvent;->getAction()I
    move-result v0
    if-nez v0, :done
    invoke-virtual {{p1}}, Landroid/view/KeyEvent;->getKeyCode()I
    move-result v0
    const/16 v1, 0x11
    const/16 v2, 0x15
    if-eq v0, v2, :move
    const/16 v1, 0x42
    const/16 v2, 0x16
    if-eq v0, v2, :move
    const/16 v1, 0x21
    const/16 v2, 0x13
    if-eq v0, v2, :move
    const/16 v1, 0x82
    const/16 v2, 0x14
    if-ne v0, v2, :done
    :move
    iget-object v0, p0, {OC}->mActivity:{SA}
    invoke-virtual {{v0}}, {SA}->getCurrentFocus()Landroid/view/View;
    move-result-object v0
    if-eqz v0, :done
    invoke-virtual {{v0, v1}}, Landroid/view/View;->focusSearch(I)Landroid/view/View;
    move-result-object v0
    if-eqz v0, :done
    invoke-virtual {{v0, v1}}, Landroid/view/View;->requestFocus(I)Z
    const/4 v0, 0x1
    iput-boolean v0, p0, {OC}->mFocusMoved:Z
    :done
    return-void
.end method

''' + KEY_METHODS
PATCHES = (
    ('views/TaskView', LAUNCH, LAUNCH_FIX),
    ('views/RecentsView', RUNNING, RUNNING + '.field public mLastTaskId:I\n'),
    ('views/RecentsView', ENDED, ENDED_FIX),
    ('views/RecentsView', RESET, RESET_FIX),
    ('TopTaskTracker', TOP, TOP_FIX),
    ('views/RecentsView', NEXT_REGS, NEXT_REGS.replace('2', '3')),
    ('views/RecentsView', STEP + NEXT, STEP + NEXT_FIX),
    ('OverviewCommandHelper', FIRST, FIRST_FIX),
    ('../launcher3/uioverrides/QuickstepLauncher', HOME_SWIPE, HOME_SWIPE_FIX),
    ('AbsSwipeUpHandler', CONTINUING, CONTINUING + '.field private mStartPage:I\n'),
    ('AbsSwipeUpHandler', START, START_FIX),
    ('AbsSwipeUpHandler', SWIPE, SWIPE.replace('5', '6')),
    ('AbsSwipeUpHandler', SWIPE_AT, SWIPE_FIX),
    ('RecentsActivity', DESTROY, DESTROY_FIX),
    ('AbsSwipeUpHandler', DRAWN, DRAWN_FIX),
    ('OrientationRectF', TOUCH + '80\n', TOUCH_FIX + '80\n'),
    ('OrientationRectF', TOUCH + '96\n', TOUCH_FIX + '96\n'),
    ('util/RecentsOrientedState', TURNED, TURNED_FIX),
)
# Left out of thor-recents-no-controller.apk, for apps that control Recents with the controller themselves.
CONTROLLER = (
    ('util/InputConsumerProxy', PAD_FIELD, PAD_FIELD + '.field private mPadX:I\n.field private mPadY:I\n'),
    ('util/InputConsumerProxy', PAD, PAD_FIX),
    ('util/InputConsumerProxy', PAD_KEY, PAD_KEY_FIX),
    ('util/InputConsumerProxy', BUTTON, BUTTON_FIX),
    ('inputconsumers/OverviewInputConsumer', KEY_FIELD, '.field private mFocusMoved:Z\n' + KEY_FIELD),
    ('inputconsumers/OverviewInputConsumer', TOUCHED, TOUCHED_FIX),
    ('inputconsumers/OverviewInputConsumer', OVERVIEW_KEY, OVERVIEW_KEY_FIX),
    ('inputconsumers/OverviewInputConsumer', KEY_METHODS, KEY_METHODS_FIX),
)


def smali(tool, *args):
    subprocess.run([JDK + '/bin/java.exe', '-cp', ROOT + '/tools/smali/*', f'com.android.tools.smali.{tool}.Main', *args], check=True)


def write_installer(apk):
    sha = hashlib.sha224(open(OUT + '/' + apk, 'rb').read()).hexdigest()
    script = open(ROOT + '/tools/thor-recents-install.sh', encoding='utf-8').read()
    assert script.count('@APK@') == script.count('@SHA224@') == 1
    script = script.replace('@APK@', apk).replace('@SHA224@', sha)
    assert len(script) <= 255  # the Thor's root service cuts off the rest
    open(OUT + '/' + apk.replace('.apk', '-install.sh'), 'w', encoding='utf-8', newline='\n').write(script)


def build(patches, apk):
    for name, anchor, fix in patches:
        path = SMALI + name + '.smali'
        code = open(path, encoding='utf-8').read()
        assert code.count(anchor) == 1, name
        open(path, 'w', encoding='utf-8', newline='\n').write(code.replace(anchor, fix))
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

    subprocess.run([sys.executable, '-I', os.path.expanduser('~/Desktop/git/thor/0tools/sign-apk.py'), WORK + '/unsigned.apk', OUT + '/' + apk], check=True)
    write_installer(apk)


shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(WORK)
src = zipfile.ZipFile(SRC)
src.extract(DEX, WORK)
smali('baksmali', 'd', '-a', '33', '-o', WORK + '/smali', WORK + '/' + DEX)
build(PATCHES, 'thor-recents-no-controller.apk')
build(CONTROLLER, 'thor-recents.apk')  # on top of the patches above
