import cv2
import math
import numpy as np
import os
import matplotlib.pyplot as plt
import time

start_time=time.time()

def Dark_channel(img,r):
    win_size = 2*r + 1
    B,G,R = cv2.split(img)
    temp = cv2.min(cv2.min(B,G),R)
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT,(win_size,win_size))
    dark = cv2.erode(temp,kernel)
    return dark

def AL_estimation(img,dark_channel):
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

# extract frames from video
cap = cv2.VideoCapture(1) #change here for input location

frame_count = 0 # count frame
while(True):
    success, frame = cap.read()
    if not success:
        break
    cv2.imshow('frame',frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break