from bottle import route, run, template, request
import subprocess

# Function to start the video output
def start_video_output():
    # Replace 'your_script.py' with the path to your Python script that generates the video output
    subprocess.Popen(['python', 'HumanDetection.py'])

@route('/')
def index():
    return template('index.html')

@route('/start', method='POST')
def start():
    start_video_output()
    return "Video output started"

if __name__ == '__main__':
    run(host='localhost', port=8080)