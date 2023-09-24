import cv2 as cv
import math
import numpy as np
import time

start_time=time.time()
#DARK CHANNEL 
def DCP(img,r):
    neighbourhood = 2*r + 1
    B,G,R = cv.split(img)    #opencv follows bgr instad of rgb
    print(len(B))
    min_bgr = cv.min(cv.min(B,G),R)   
    kernel = cv.getStructuringElement(cv.MORPH_RECT,(neighbourhood,neighbourhood))
    dark = cv.erode(min_bgr,kernel)
    #RETURNS DARK CHNANEL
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
    A = cv.min(AL,thread)
    return A


def Guided_filter(I,p,r,eps):
    mean_I = cv.boxFilter(I, cv.CV_64F, (r,r))
    mean_p = cv.boxFilter(p, cv.CV_64F, (r,r))
    corr_I = cv.boxFilter(I*I, cv.CV_64F, (r,r))
    corr_Ip = cv.boxFilter(I*p, cv.CV_64F, (r,r))
    
    var_I = corr_I - mean_I*mean_I
    cov_Ip = corr_Ip - mean_I*mean_p
    
    a = cov_Ip / (var_I + eps)
    b = mean_p - a*mean_I
    
    mean_a = cv.boxFilter(a, cv.CV_64F, (r,r))
    mean_b = cv.boxFilter(b, cv.CV_64F, (r,r))
    
    q = mean_a * I + mean_b
    
    return q

def dehaze_frame(img, r, n = 8, thre = 0.1, eps = 0.001, omega = 0.8):    
    #img_pro = img.astype('float64')/255
    img_pro = np.float64(img)/255
    J_dark = DCP(img_pro, r)
    A = EstimateAL(img_pro, J_dark)
    t = EstimateTransmap(img_pro, A, r, omega)
    
    img_gray = cv.cvtColor(img, cv.COLOR_BGR2GRAY)
    img_gray = np.float64(img_gray)/255
    t_ref = Guided_filter(img_gray,t,r*n,eps)
    
    t_thre = cv.max(t_ref, thre)
    ret = np.empty(img_pro.shape, img_pro.dtype)
    for i in range(3):
        ret[:,:,i] = (img_pro[:,:,i]-A[0,i])/t_thre + A[0,i]
    
    return ret

# extract frames from video
capture = cv.VideoCapture(0) #change here for input location

frame_count = 0 # count frame


#REALTIME DEHAZING
while(True):
    success, frame = capture.read()
    if not success:
        break
    cv.imshow('frame',frame)
    if cv.waitKey(1) & 0xFF == ord('q'):
        break

    # dehaze each frame
    dehazed_frame = dehaze_frame(frame, 5, n=8)
    cv.imshow('dehazed',dehazed_frame)
    frame_count = frame_count +1 #mine

capture.release()


start_dehazing=time.time()

end_time=time.time()


#print("time to read=",start_dehazing-start_time)
# print("time to dehaze_frame=",dehazed_by-start_dehazing)
#print("time to build=",end_time-dehazed_by)
