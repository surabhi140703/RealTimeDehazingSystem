import cv2 
import math
import numpy as np
import mediapipe as mp

#DARK CHANNEL 
def DCP(img,r):
    win_size = 2*r + 1
    B,G,R = cv2.split(img)   #opencv follows bgr instad of rgb
    temp = cv2.min(cv2.min(B,G),R)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT,(win_size,win_size))
    dark = cv2.erode(temp,kernel)
    return dark

def EstimateTransmap(img, A, r, omega):
    #omega = 0.95
    img_temp = np.empty(img.shape, img.dtype)
    for i in range(3):
        img_temp[:,:,i] = img[:,:,i]/A[0,i]
    trans = 1 - omega*DCP(img_temp, r)
    return trans

#ATMOSPHERIC LIGHT
def EstimateAL(img,dark_channel):
    h,w = img.shape[:2]
    img_size = h*w
    num_pixel = int(max(math.floor(img_size/1000),1))
    
    img_temp = img.reshape(img_size,3)
    dark_temp = dark_channel.reshape(img_size,1)
    
    index = dark_temp[:,0].argsort()
    index_use = index[img_size-num_pixel:]
    
    AL_sum = np.zeros([1,3])
    for i in range(num_pixel):
        AL_sum = AL_sum + img_temp[index_use[i]]
        
    AL = AL_sum/num_pixel
    thread = np.array([[0.95,0.95,0.95]])
    A = cv2.min(AL,thread)
    return A

def Guided_filter(I,p,r,eps):
    mean_I = cv2.boxFilter(I, cv2.CV_64F, (r,r))
    mean_p = cv2.boxFilter(p, cv2.CV_64F, (r,r))
    corr_I = cv2.boxFilter(I*I, cv2.CV_64F, (r,r))
    corr_Ip = cv2.boxFilter(I*p, cv2.CV_64F, (r,r))
    
    var_I = corr_I - mean_I*mean_I
    cov_Ip = corr_Ip - mean_I*mean_p
    
    a = cov_Ip / (var_I + eps)
    b = mean_p - a*mean_I
    
    mean_a = cv2.boxFilter(a, cv2.CV_64F, (r,r))
    mean_b = cv2.boxFilter(b, cv2.CV_64F, (r,r))
    
    q = mean_a * I + mean_b
    
    return q

def dehaze_frame(img, r, n = 8, thre = 0.1, eps = 0.001, omega = 0.8):    
    img_pro = np.float64(img)/255
    J_dark = DCP(img_pro, r)
    A = EstimateAL(img_pro, J_dark)
    t = EstimateTransmap(img_pro, A, r, omega)
    
    img_gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    img_gray = np.float64(img_gray)/255
    t_ref = Guided_filter(img_gray,t,r*n,eps)
    
    t_thre = cv2.max(t_ref, thre)
    ret = np.empty(img_pro.shape, img_pro.dtype)
    for i in range(3):
        ret[:,:,i] = (img_pro[:,:,i]-A[0,i])/t_thre + A[0,i]
    
    return ret

capture = cv2.VideoCapture(0)  #change here for input location
# capture = cv2.VideoCapture("HumanDetectSmoke.mp4")
mp_drawing = mp.solutions.drawing_utils
mp_pose = mp.solutions.pose
skip_frames=1
with mp_pose.Pose(min_detection_confidence=0.5, min_tracking_confidence=0.5) as pose:
    frame_count = 0 
    while(True):
        success, frame = capture.read()
        if not success:
            break
        # cv2.imshow('frame',frame)
        if cv2.waitKey(1) & 0xFF == ord('q'): #exit if press q
            break
        if frame_count % skip_frames == 0:
        # Process the frame here or perform any other desired operations
            cv2.imshow('Frame', frame)
            dehazed_frame = dehaze_frame(frame, 5, n=8)
            cv2.imshow('dehazed',dehazed_frame)
            dehazed_frame = cv2.convertScaleAbs(dehazed_frame, alpha=255.0)  # Scale to the full 8-bit range
            dehazed_frame = cv2.cvtColor(dehazed_frame, cv2.COLOR_BGR2RGB)
            dehazed_frame.flags.writeable = False
            results = pose.process(dehazed_frame)
            dehazed_frame.flags.writeable = True
            dehazed_frame = cv2.cvtColor(dehazed_frame, cv2.COLOR_RGB2BGR)
            mp_drawing.draw_landmarks(dehazed_frame, results.pose_landmarks, mp_pose.POSE_CONNECTIONS)
            cv2.imshow('Pose Detection', dehazed_frame)
        frame_count = frame_count + 1 
    capture.release()

