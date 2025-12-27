import cv2
import numpy as np
import os
from PIL import Image
import time



# 采集人脸数据
def collect_face_data():
    
    # 初始化摄像头
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("无法打开摄像头")
        return False
    
    # 初始化人脸检测器
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
    
    # 输入用户ID
    user_id = input("请输入用户ID: ")
    count = 0
    max_images = 70
    last_save_time = time.time()
    
    print("开始采集面部数据，请对准摄像头...")
    
    start_time = time.time()
    timeout = 60  # 超时时间（秒）
    
    while True:
        # 检查是否超时
        if time.time() - start_time > timeout:
            print("采集超时，请确保光线充足且面部正对摄像头")
            break
            
        ret, img = cap.read()
        if not ret:
            print("无法获取图像")
            break
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(
            gray, 
            scaleFactor=1.2, 
            minNeighbors=5, 
            minSize=(100, 100)
        )
        
        for (x, y, w, h) in faces:
            cv2.rectangle(img, (x, y), (x + w, y + h), (255, 0, 0), 2)
            
            # 添加延时，确保采集到不同角度的人脸
            current_time = time.time()
            if current_time - last_save_time > 0.5 and count < max_images:
                count += 1
                cv2.imwrite(f"dataset/User.{user_id}.{count}.jpg", gray[y:y + h, x:x + w])
                last_save_time = current_time
                print(f"已采集: {count}/{max_images}")
        
        cv2.imshow('image', img)
        
        # 按ESC键退出
        if cv2.waitKey(1) == 27:
            break
            
        if count >= max_images:
            break
    
    print("采集完成")
    cap.release()
    cv2.destroyAllWindows()
    return True

# 训练人脸识别模型
def train_face_model():
    # 检查数据集是否存在
    if not os.path.exists('dataset') or len(os.listdir('dataset')) == 0:
        print("数据集为空或不存在，请先采集人脸数据")
        return False
    
    # 加载人脸检测器
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    detector = cv2.CascadeClassifier("haarcascade_frontalface_default.xml")
    
    # 准备训练数据
    def get_images_and_labels(path):
        image_paths = [os.path.join(path, f) for f in os.listdir(path)]
        face_samples = []
        ids = []
        
        for image_path in image_paths:
            try:
                PIL_img = Image.open(image_path).convert('L')
                img_numpy = np.array(PIL_img, 'uint8')
                id = int(os.path.split(image_path)[-1].split(".")[1])
                faces = detector.detectMultiScale(img_numpy)
                
                for (x, y, w, h) in faces:
                    face_samples.append(img_numpy[y:y + h, x:x + w])
                    ids.append(id)
            except Exception as e:
                print(f"处理图像 {image_path} 时出错: {e}")
                continue
        
        return face_samples, ids
    
    print("正在训练人脸数据...")
    faces, ids = get_images_and_labels('dataset')
    
    if len(faces) == 0:
        print("没有找到可训练的人脸数据")
        return False
    
    recognizer.train(faces, np.array(ids))
    
    # 保存训练模型
    recognizer.write('trainer.yml')
    print("训练完成")
    return True

# 识别人脸
def recognize_faces():
    # 检查训练模型是否存在
    if not os.path.exists('trainer.yml'):
        print("训练模型不存在，请先训练模型")
        return
    
    # 加载训练好的模型
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    recognizer.read('trainer.yml')
    
    # 加载人脸检测器
    face_cascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
    
    # 初始化摄像头
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("无法打开摄像头")
        return
    
    font = cv2.FONT_HERSHEY_SIMPLEX
    confidence_threshold = 20  # 置信度阈值
    
    print("开始人脸识别...")
    
    while True:
        ret, img = cap.read()
        if not ret:
            print("无法获取图像")
            break
            
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(
            gray, 
            scaleFactor=1.2, 
            minNeighbors=5, 
            minSize=(100, 100)
        )
        
        for (x, y, w, h) in faces:
            cv2.rectangle(img, (x, y), (x + w, y + h), (0, 255, 0), 2)
            id, confidence = recognizer.predict(gray[y:y + h, x:x + w])
            
            # 计算置信度百分比
            confidence = 100 - confidence
            
            # 如果置信度高于阈值，显示识别结果
            if confidence > confidence_threshold:
                cv2.putText(img, f"ID:{id} ({int(confidence)}%)", (x + 5, y - 5), font, 1, (255, 255, 255), 2)
            else:
                cv2.putText(img, "Unknown", (x + 5, y - 5), font, 1, (255, 255, 255), 2)
        
        cv2.imshow('Face Recognition', img)
        
        # 按ESC键退出
        if cv2.waitKey(1) == 27:
            break
    
    print("识别完成")
    cap.release()
    cv2.destroyAllWindows()

# 主函数
def main():
    while True:
        print("\n=== 人脸识别系统 ===")
        print("1. 采集人脸数据")
        print("2. 训练人脸模型")
        print("3. 识别人脸")
        print("4. 退出")
        
        choice = input("请选择功能 (1-4): ")
        
        if choice == '1':
            collect_face_data()
        elif choice == '2':
            train_face_model()
        elif choice == '3':
            recognize_faces()
        elif choice == '4':
            print("感谢使用，再见！")
            break
        else:
            print("无效选择，请重新输入")

if __name__ == '__main__':
    main()
