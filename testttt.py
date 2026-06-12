import cv2
import time
import sys
import serial

# --- LOAD OPENCV HAAR CASCADES ---
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye_tree_eyeglasses.xml')

# --- INITIALIZE ARDUINO NANO ---
# Change 'COM3' to your Nano's port (e.g., COM4, COM5, or /dev/ttyUSB0 on Mac/Linux)
try:
    nano = serial.Serial('COM3', 9600, timeout=0.1)
    time.sleep(2) # Give the Nano 2 seconds to reboot after connecting
    print("Nano Connected Successfully!")
except Exception as e:
    print("Warning: Nano not found. Check your COM port.")
    nano = None

# --- CONFIGURATION ---
DROWSY_THRESHOLD_TIME = 1.5  

# --- TRACKING VARIABLES ---
closed_timer_start = None
alarm_active = False

cap = cv2.VideoCapture(0)

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)  
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

    eyes_detected = False
    face_detected = False
    status_text = "STATUS: SEARCHING FOR FACE..."
    status_color = (0, 165, 255) 

    for (x, y, w, h) in faces:
        face_detected = True
        cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)

        roi_gray = gray[y:y + int(h/2), x:x + w]
        roi_color = frame[y:y + int(h/2), x:x + w]

        eyes = eye_cascade.detectMultiScale(roi_gray, scaleFactor=1.1, minNeighbors=3)

        if len(eyes) > 0:
            eyes_detected = True
            status_text = "STATUS: EYES OPEN"
            status_color = (0, 255, 0) 
            
            for (ex, ey, ew, eh) in eyes:
                cv2.rectangle(roi_color, (ex, ey), (ex + ew, ey + eh), (0, 255, 0), 2)

    # --- LOGIC & HARDWARE TRIGGER ---
    if face_detected and not eyes_detected:
        status_text = "STATUS: EYES CLOSED"
        status_color = (0, 0, 255) 

        if closed_timer_start is None:
            closed_timer_start = time.time()
        else:
            elapsed_time = time.time() - closed_timer_start
            if elapsed_time >= DROWSY_THRESHOLD_TIME:
                status_text = "!!! ALARM TRIGGERED !!!"
                
                # Send 'Y' to Nano to turn on Buzzer/LED
                if not alarm_active:
                    if nano:
                        nano.write(b'Y')
                    alarm_active = True
                    sys.stdout.write('\a') # Backup PC beep
                    sys.stdout.flush()
    else:
        closed_timer_start = None
        # Send 'N' to Nano to turn off Buzzer/LED safely
        if alarm_active:
            if nano:
                nano.write(b'N')
            alarm_active = False

    # --- RENDER UI ---
    cv2.putText(frame, status_text, (30, 45), cv2.FONT_HERSHEY_DUPLEX, 1.0, status_color, 2)

    if face_detected and not eyes_detected and closed_timer_start:
        progress = min((time.time() - closed_timer_start) / DROWSY_THRESHOLD_TIME, 1.0)
        bar_width = int(progress * 250)
        cv2.rectangle(frame, (30, 70), (280, 85), (100, 100, 100), 1)
        cv2.rectangle(frame, (30, 70), (30 + bar_width, 85), status_color, -1)

    cv2.imshow('Drowsiness Detector connected to Nano', frame)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Clean exit
if nano:
    nano.write(b'N') # Ensure alarm is off before closing
    nano.close()
cap.release()
cv2.destroyAllWindows()