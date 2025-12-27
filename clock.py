import RPi.GPIO as GPIO
import cv2
import time
import threading
import subprocess
import re
import LCD1602

# 全局变量
is_alarm = False
alarm_code = "123"  # 报警解除码
input_code = ""  # 用户输入的代码
alarm_thread = None
buzzer_pwm = None


# 初始化GPIO
def setup_gpio():
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    # 按钮
    GPIO.setup(17, GPIO.IN, pull_up_down=GPIO.PUD_UP)
    # LED灯
    GPIO.setup(22, GPIO.OUT)  # 红色
    GPIO.setup(5, GPIO.OUT)  # 绿色
    # 蜂鸣器
    GPIO.setup(27, GPIO.OUT)
    GPIO.output(27, GPIO.HIGH)
    GPIO.output(5, GPIO.LOW)
    GPIO.output(22, GPIO.LOW)

    # 初始化蜂鸣器PWM
    global buzzer_pwm
    buzzer_pwm = GPIO.PWM(27, 440)
    buzzer_pwm.start(0)


# 蜂鸣器控制函数
def play_music():
    # 音符频率定义
    Tone_CL = [0, 131, 147, 165, 175, 196, 211, 248]  # 低C音符
    Tone_CM = [0, 262, 294, 330, 350, 393, 441, 495]  # 中C音符
    Tone_CH = [0, 525, 589, 661, 700, 786, 882, 990]  # 高C音符

    # 歌曲配置
    song = [
        Tone_CM[3], Tone_CM[5], Tone_CM[6], Tone_CM[3],
        Tone_CM[2], Tone_CM[3], Tone_CM[5], Tone_CM[6],
        Tone_CH[1], Tone_CM[6], Tone_CM[5], Tone_CM[1],
        Tone_CM[3], Tone_CM[2], Tone_CM[2], Tone_CM[3],
        Tone_CM[5], Tone_CM[2], Tone_CM[3], Tone_CM[3],
        Tone_CL[6], Tone_CL[6], Tone_CL[6], Tone_CM[1],
        Tone_CM[2], Tone_CM[3], Tone_CM[2], Tone_CL[7],
        Tone_CL[6], Tone_CM[1], Tone_CL[5]
    ]
    beat = [
        1, 1, 3, 1, 1, 3, 1, 1,
        1, 1, 1, 1, 1, 3, 1,
        1, 3, 1, 1, 1, 1, 1, 1,
        1, 2, 1, 1, 1, 1, 1, 1,
        1, 1, 3]

    # 激活蜂鸣器
    buzzer_pwm.ChangeDutyCycle(50)  # 设置占空比为50%
    for i in range(1, len(song)):
        buzzer_pwm.ChangeFrequency(song[i])
        time.sleep(beat[i] * 0.5)
    # 播放完成后关闭蜂鸣器
    buzzer_pwm.ChangeDutyCycle(0)  # 设置占空比为0（静音）


def alarm_beep():
    # 激活蜂鸣器
    buzzer_pwm.ChangeDutyCycle(50)  # 设置占空比为50%
    time.sleep(0.5)
    # 关闭蜂鸣器
    buzzer_pwm.ChangeDutyCycle(0)  # 设置占空比为0（静音）


# 报警功能
def alarm_sequence():
    global is_alarm
    is_alarm = True
    while is_alarm:
        # 红灯闪烁 + 蜂鸣器报警
        GPIO.output(22, GPIO.HIGH)
        alarm_beep()
        GPIO.output(22, GPIO.LOW)
        time.sleep(0.5)


# 人脸识别
def face_recognition():
    # 加载训练模型
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read('trainer.yml')

    # 加载人脸检测器
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')

    # 初始化摄像头
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("无法打开摄像头")
        return False

    recognized = False
    try:
        while True:
            ret, img = cap.read()
            if not ret:
                print("无法获取图像")
                break

            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(
                gray, scaleFactor=1.2, minNeighbors=5, minSize=(100, 100)
            )

            for (x, y, w, h) in faces:
                cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
                id, confidence = recognizer.predict(gray[y:y + h, x:x + w])
                confidence = 100 - confidence  # 转换为置信度百分比

                # 设置置信度阈值
                if confidence > 10:  # 识别成功
                    print("主人识别成功，开门！")
                    LCD1602.write(0, 0, 'Welcome!')
                    LCD1602.write(0, 1, 'Open the door')
                    recognized = True
                    break
                else:  # 识别失败
                    print("陌生人识别失败，报警！")
                    LCD1602.write(0, 0, 'Recognition failed')
                    LCD1602.write(0, 1, 'Start waring')
                    return False

            if recognized:
                break

            cv2.imshow('Face Recognition', img)
            if cv2.waitKey(1) == ord('q'):
                break
    finally:
        cap.release()
        cv2.destroyAllWindows()

    return recognized


# 开门操作
def unlock_door():
    # 绿灯亮 + 播放音乐
    GPIO.output(5, GPIO.HIGH)
    play_music()
    time.sleep(5)
    GPIO.output(5, GPIO.LOW)


# 按钮回调函数
def button_callback(channel):
    global is_alarm, alarm_thread

    if is_alarm:  # 如果正在报警，停止报警
        is_alarm = False
        print("报警已停止")
        LCD1602.write(0, 1, 'Stop warning')
        GPIO.output(22, GPIO.LOW)  # 关闭红灯
    else:  # 否则进行人脸识别
        print("开始人脸识别...")
        LCD1602.clear()
        LCD1602.write(0, 0, 'Face Recognition')
        if face_recognition():
            unlock_door()
        else:
            # 启动报警线程
            alarm_thread = threading.Thread(target=alarm_sequence)
            alarm_thread.start()


# 红外遥控处理
def process_ir_input(digit):
    global input_code, is_alarm, alarm_thread

    input_code += digit
    print(f"输入的代码: {input_code}")
    LCD1602.write(0, 1, input_code)

    # 检查是否输入完成
    if len(input_code) == len(alarm_code):
        if input_code == alarm_code:  # 正确解除码
            print("报警解除码正确，停止报警")
            LCD1602.clear()
            LCD1602.write(0, 1, 'Open the door!')
            LCD1602.write(0, 0, 'Right password')
            is_alarm = False
            GPIO.output(22, GPIO.LOW)  # 关闭红灯
            unlock_door()
        else:  # 错误解除码
            print("报警解除码错误")
            LCD1602.clear()
            LCD1602.write(0,0, 'Error password')
        input_code = ""  # 重置输入


# 红外监听线程
def ir_input_monitor():
    process = subprocess.Popen(['irw'], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    while True:
        line = process.stdout.readline().decode('utf-8').strip()
        if line:
            match = re.search(r'KEY_NUMERIC_(\d+)', line)
            if match:
                digit = match.group(1)
                process_ir_input(digit)


# 主函数
def main():
    # 初始化系统
    setup_gpio()
    LCD1602.init(0x27, 1)
    LCD1602.write(0, 0, 'System Ready... ')

    # 设置按钮中断
    GPIO.add_event_detect(17, GPIO.FALLING, callback=button_callback, bouncetime=200)

    # 启动红外监听线程
    ir_thread = threading.Thread(target=ir_input_monitor, daemon=True)
    ir_thread.start()

    print("智能门锁系统已启动，等待按钮按下或红外输入...")

    try:
        while True:
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("程序已退出")
    finally:
        buzzer_pwm.stop()
        GPIO.cleanup()


if __name__ == "__main__":
    main()
