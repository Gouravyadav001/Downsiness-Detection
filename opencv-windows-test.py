import cv2
import time
import sys

# --- LOAD BUILT-IN OPENCV HAAR CASCADES ---
# These XML files come pre-installed with the opencv-python library
face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
eye_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_eye_tree_eyeglasses.xml')

# --- CONFIGURATION ---
DROWSY_THRESHOLD_TIME = 1.5  # Seconds eyes must be missing/closed to trigger alarm

# --- TRACKING VARIABLES ---
closed_timer_start = None

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Could not open your webcam.")
    sys.exit()

print("-------------------------------------------------------")
print("PURE OPENCV ACCURACY TESTER STARTING...")
print("Press 'q' on the video window to safely close.")
print("-------------------------------------------------------")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)  
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY) # Haar cascades need grayscale to work

    # Detect faces in the frame
    faces = face_cascade.detectMultiScale(gray, scaleFactor=1.3, minNeighbors=5)

    eyes_detected = False
    face_detected = False
    status_text = "STATUS: SEARCHING FOR FACE..."
    status_color = (0, 165, 255) # Orange

    for (x, y, w, h) in faces:
        face_detected = True
        
        # Draw a blue box around the face
        cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)

        # Eyes are always in the upper half of the face. 
        # We isolate this Region of Interest (ROI) to stop nostrils/mouths from being counted as eyes.
        roi_gray = gray[y:y + int(h/2), x:x + w]
        roi_color = frame[y:y + int(h/2), x:x + w]

        # Detect eyes within the upper half of the face
        eyes = eye_cascade.detectMultiScale(roi_gray, scaleFactor=1.1, minNeighbors=3)

        if len(eyes) > 0:
            eyes_detected = True
            status_text = "STATUS: EYES OPEN"
            status_color = (0, 255, 0) # Green
            
            # Draw green boxes around the eyes
            for (ex, ey, ew, eh) in eyes:
                cv2.rectangle(roi_color, (ex, ey), (ex + ew, ey + eh), (0, 255, 0), 2)

    # --- LOGIC & ALARM TIMING ---
    # If a face is on screen, but the eye detector finds 0 eyes, they are likely closed
    if face_detected and not eyes_detected:
        status_text = "STATUS: EYES CLOSED"
        status_color = (0, 0, 255) # Red

        if closed_timer_start is None:
            closed_timer_start = time.time()
        else:
            elapsed_time = time.time() - closed_timer_start
            if elapsed_time >= DROWSY_THRESHOLD_TIME:
                status_text = "!!! ALARM TRIGGERED !!!"
                # Cross-platform system beep
                sys.stdout.write('\a')
                sys.stdout.flush()
    else:
        closed_timer_start = None

    # --- RENDER UI ---
    cv2.putText(frame, status_text, (30, 45), cv2.FONT_HERSHEY_DUPLEX, 1.0, status_color, 2)

    if face_detected and not eyes_detected and closed_timer_start:
        progress = min((time.time() - closed_timer_start) / DROWSY_THRESHOLD_TIME, 1.0)
        bar_width = int(progress * 250)
        cv2.rectangle(frame, (30, 70), (280, 85), (100, 100, 100), 1)
        cv2.rectangle(frame, (30, 70), (30 + bar_width, 85), status_color, -1)

    cv2.imshow('Pure OpenCV Tester', frame)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()