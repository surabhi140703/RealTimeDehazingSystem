import cv2
import math

import time

from tkinter import *
from tkinter import Tk, Canvas, PhotoImage, Label, Button, Toplevel, filedialog, messagebox
from PIL import Image, ImageTk
import numpy as np

#DARK CHANNEL 
def DCP(img,r):
    neighbourhood = 2*r + 1
    B,G,R = cv2.split(img)    #opencv follows bgr instad of rgb
    print("bruh")
    print(len(B))
    min_bgr = cv2.min(cv2.min(B,G),R)   
    kernel = cv2.getStructuringElement(cv2.MORPH_RECT,(neighbourhood,neighbourhood))
    dark = cv2.erode(min_bgr,kernel)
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
    A = cv2.min(AL,thread)
    return A
def estimate_haze_density(image):
#calculating dark channel of the image
    dark_channel = DCP(image)

#estimating atmospheric light
    atmospheric_light = EstimateAL(image, dark_channel)

#ealculating haze density
    haze_density = 1.0 - (np.min(atmospheric_light) / 255.0)

    return haze_density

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
    #img_pro=img.astype('float64')/255
    img_pro=np.float64(img)/255
    J_dark=DCP(img_pro, r)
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

# # extract frames from video
# capture = cv2.VideoCapture(0) #change here for input location

# frame_count = 0 #count frame


# #REALTIME DEHAZING
# while(True):
#     success, frame = capture.read()
#     if not success:
#         break
#     cv2.imshow('frame',frame)
#     if cv2.waitKey(1) & 0xFF == ord('q'):
#         break

#  #dehazing each frame
#     dehazed_frame = dehaze_frame(frame, 5, n=8)
#     cv2.imshow('dehazed',dehazed_frame)
#     frame_count = frame_count +1 #mine

# capture.release()






class App:
    bgi = None
    # original_image=None
    open_window_count = 0
    def __init__(self, master):
        App.open_window_count += 1
        print(App.open_window_count)

        self.master = master
        self.master.title("Dehazing App")
        # self.master.state('zoomed')
        self.master.iconbitmap("icon (2).ico")
        # self.master.iconphoto(True, icon_image)

        # background_image=PhotoImage(file="Capture.png")
        App.bgi=PhotoImage(file="Capture.png")
        background_image=App.bgi
        # bg_lbl=Label(self.master, image=background_image)       
        # bg_lbl.pack()
        self.background_canvas = Canvas(self.master, width=background_image.width(), height=background_image.height())
        self.background_canvas.pack(fill="both", expand=True)
        self.background_canvas.create_image(0, 0, anchor=NW, image=background_image)
        if(background_image):
            print(f"Image size: {background_image.width()} x {background_image.height()}")
        else:
            print("oop")
        welcome_label = Label(self.master, text="Welcome to Dehazing System", font=("Helvetica", 24))
        welcome_label.pack(pady=20)

        # self.original_image_label = Label(self.master, text="Original Image")
        # self.original_image_label.pack()

        # self.original_canvas = Canvas(self.master)
        # self.original_canvas.pack()

        # self.dehazed_image_label = Label(self.master, text="Dehazed Image")
        # self.dehazed_image_label.pack()

        # self.dehazed_canvas = Canvas(self.master)
        # self.dehazed_canvas.pack()
        # Option buttons
        self.upload_image_button = Button(self.master, text="Upload Image", command=self.upload_image)
        self.upload_video_button = Button(self.master, text="Upload Video", command=self.upload_video)
        self.start_realtime_button = Button(self.master, text="Start Realtime Dehazing", command=self.start_realtime)

        # Pack option buttons
        self.upload_image_button.pack(pady=10)
        self.upload_video_button.pack(pady=10)
        self.start_realtime_button.pack(pady=10)
        
        # Bind the function to handle window close event
        self.master.protocol("WM_DELETE_WINDOW", self.on_close)



    def on_close(self):
        
        App.open_window_count -= 1
        print("UMRK")
        print(App.open_window_count)
        # Handle window close event
        self.master.destroy()
                # If all windows are closed, exit the program
        if App.open_window_count == 0:
            root.quit()

    def create_option_window(self, option):
        App.open_window_count += 1
        # Create a new window for further steps
        # self.master.withdraw()
        # self.master.destroy()
        self.option_window = Toplevel()
        self.option_window.iconbitmap("icon (2).ico")
        self.option_window.title(f"Option: {option}")

        # Back button
        back_button = Button(self.option_window, text="Back to Homepage", command=self.back_to_homepage)
        back_button.pack(pady=10)
        # self.option_window.state('zoomed')
        # Additional steps based on the chosen option
        if option == "Upload Image":
            # Add your logic for uploading an image
            print("Perform upload image steps here")
        elif option == "Upload Video":
            # Add your logic for uploading a video
            print("Perform upload video steps here")
        elif option == "Start Realtime Dehazing":
            # Add your logic for starting realtime dehazing
            print("Perform realtime dehazing steps here")
        

    def back_to_homepage(self):
        # Destroy the option window and go back to the homepage
        # self.master.deiconify()
        
        if self.option_window:
            self.option_window.destroy()
            App.open_window_count -= 1
        

    def upload_image(self):
        # print("Selected 'Upload Image'")
        self.create_option_window("Upload Image")
        upload_image_label = Label(self.option_window, text="Upload Image to be Dehazed", font=("Helvetica", 18))
        upload_image_label.pack(pady=10)

        # Button to upload image
        upload_button = Button(self.option_window, text="Upload Image", command=self.choose_image)
        upload_button.pack(pady=10)

        # file_path = filedialog.askopenfilename(title="Select an Image", filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.gif")])
        # if file_path:
        #     print(f"Selected Image: {file_path}")

    # def create_upload_image_page(self):
    #     upload_image_label = Label(self.option_window, text="Upload Image Page", font=("Helvetica", 18))
    #     upload_image_label.pack(pady=10)

    #     # Button to upload image
    #     upload_button = Button(self.option_window, text="Upload Image", command=self.choose_image)
    #     upload_button.pack(pady=10)

    def choose_image(self):
        original_canvas = Canvas(self.option_window)
        dehazed_canvas = Canvas(self.option_window)
        original_canvas.pack(side="left", fill="both", expand=True)
        dehazed_canvas.pack(side="right", fill="both", expand=True)
        original_label = Label(self.option_window, text="Original Image")
        original_label.place(x=self.master.winfo_screenwidth() // 4, y=self.master.winfo_screenheight()//5)
        dehazed_label = Label(self.option_window, text="Dehazed Image")
        dehazed_label.place(x=3 * self.master.winfo_screenwidth() // 4, y=self.master.winfo_screenheight()//5)

        file_path = filedialog.askopenfilename(title="Select an Image", filetypes=[("Image Files", "*.png;*.jpg;*.jpeg;*.gif")])
        if file_path:
            print(f"Selected Image: {file_path}")
            # You can add further processing or display the selected image if needed.
            # Load the original image
            original_image = cv2.imread(file_path)
            original_image = cv2.cvtColor(original_image, cv2.COLOR_BGR2RGB)
            # cv2.imwrite(original_image)
            original_image = Image.fromarray(original_image)
            original_photo = ImageTk.PhotoImage(original_image)

            # Display the original image on the left canvas
            original_canvas.create_image(0, 0, anchor="nw", image=original_photo)
            original_canvas.image = original_photo

            
            cap = cv2.imread(file_path)
            cap = cv2.cvtColor(cap, cv2.COLOR_BGR2RGB)
            start_time=time.time()
            output=dehaze_frame(cap,4,8)*255
            # output = cv2.cvtColor(output, cv2.COLOR_BGR2RGB)
            # print(output)
            end_time=time.time()
            output=output.astype(np.uint8)
            # print("PPRINTING OP")
            # print(output)
            
            total_time=end_time-start_time
                    # Convert the dehazed image to PhotoImage
            dehazed_photo = ImageTk.PhotoImage(Image.fromarray(output))

            # Display the dehazed image on the right canvas
            dehazed_canvas.create_image(0, 0, anchor="nw", image=dehazed_photo)
            dehazed_canvas.image = dehazed_photo
            t = Label(self.option_window, text=f"Time taken to dehaze: {total_time} milliseconds")
            t.place(x=self.option_window.winfo_screenwidth() // 3, y=self.option_window.winfo_screenheight()-100)
                    # Add download button
            download_button = Button(self.option_window, text="Download Dehazed Image", command=lambda: self.download_dehazed(output))
            download_button.place(x=0 ,y=0)

    def download_dehazed(self, dehazed_image):
        file_path = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Files", "*.png")])

        if file_path:
            Image.fromarray(dehazed_image).save(file_path)
            # print(f"Dehazed image saved at: {file_path}")
            messagebox.showinfo("Download Completed", f"Dehazed image saved at: {file_path}")

    def upload_video(self):
        self.create_option_window("Upload Video")
        upload_video_label = Label(self.option_window, text="Upload Video to be Dehazed", font=("Helvetica", 18))
        upload_video_label.pack(pady=10)

        # Button to upload image
        upload_button = Button(self.option_window, text="Upload Video", command=self.choose_video)
        upload_button.pack(pady=10)


    def choose_video(self):
        dehazed_canvas = Canvas(self.option_window)
        dehazed_canvas.pack(expand=True)
        dehazed_label = Label(self.option_window, text="Dehazed Video")
        dehazed_label.place(x=3 * self.master.winfo_screenwidth() // 4, y=self.master.winfo_screenheight()//5)

        file_path = filedialog.askopenfilename(title="Select a Video", filetypes=[("Video Files", "*.mp4;*.avi;*.mkv")])
        button_frame = Frame(self.option_window)
        button_frame.pack(pady=10)


        def preview():
            if file_path:
                # extract frames from video
                capture = cv2.VideoCapture(file_path) #change here for input location
                #REALTIME DEHAZING
                # success=1
                skip=30
                while True:
                    print("image loop")
                    for i in range(skip):#skipping 5 frames 
                        success, frame = capture.read()
                        if not success:
                            cv2.destroyAllWindows()
                            break
                        if cv2.waitKey(1) & 0xFF == ord('q'):
                            cv2.destroyAllWindows()
                            break

                #dehazing every 5th frame
                    dehazed_frame = dehaze_frame(frame, 5, n=8)
                    cv2.imshow('dehazed',dehazed_frame)

                capture.release()
            t = Label(self.option_window, text=f"Press Q to stop previewing dehazed video")
            t.place(x=self.option_window.winfo_screenwidth() // 3, y=self.option_window.winfo_screenheight()-100)
        def download():
            output_path = filedialog.asksaveasfilename(defaultextension="*.avi", filetypes=[("avi Files", "*.avi")])
            capture = cv2.VideoCapture(file_path)
            fps = int(capture.get(cv2.CAP_PROP_FPS))
            width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))

            # Create VideoWriter for the dehazed video
            fourcc = cv2.VideoWriter_fourcc(*'XVID')  # You can use other codecs, e.g., 'MJPG', 'MP4V', 'XVID', etc.
            out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

            # Dehaze and write each frame
            
            while True:
                print("success")
                for i in range(1):
                    success, frame = capture.read()
                    print(success)
                if not success:
                    # capture.release()
                    # out.release()
                    break

                dehazed_frame = dehaze_frame(frame, 5, n=8) * 255
                dehazed_frame = dehazed_frame.astype(np.uint8)
                out.write(dehazed_frame)
            messagebox.showinfo("Download Completed", f"Dehazed video saved at: {output_path}")
            # Release resources
            capture.release()
            out.release()
            # Preview Button
            print("RELEASED AND EXITTED DOWNLOAD FXN")
        preview_button = Button(button_frame, text="Preview Dehazed Video", command=preview)
        preview_button.pack(side="left", padx=10)

        # Download Button
        download_button = Button(button_frame, text="Download Dehazed Video", command=download)
        download_button.pack(side="left", padx=10)            
    def start_realtime(self):
        print("Starting Realtime Dehazing")
        self.create_option_window("Start Realtime Dehazing")
        # self.choose_file_button = Button(self.master, text="Choose Image", command=self.choose_image)
        # self.choose_file_button.pack()

        # self.dehaze_button = Button(self.master, text="Dehaze", command=self.dehaze_image)
        # self.dehaze_button.pack()

        self.image_path = None
if __name__ == "__main__":
    root = Tk()
    app = App(root)
    root.config(bg="black")
    root.iconbitmap("icon (2).ico")
    root.mainloop()