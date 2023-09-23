import cv2
cap = cv2.VideoCapture(0)
while(True):
    success,frame = cap.read()
    if success == False:
        break
    cv2.imshow('Commit 1',frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break