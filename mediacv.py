import cv2
import mediapipe as mp
import serial
import time
import sys

# --- CONFIGURATION ---
# Change 'COM3' to your Arduino Nano's actual port (e.g., 'COM4', '/dev/ttyUSB0')
SERIAL_PORT = 'COM3' 
BAUD_RATE = 9600
DROWSY_THRESHOLD_TIME = 1.5  # Seconds eyes must be closed to trigger alarm
EYE_CLOSURE_THRESHOLD = 4.5  # Pixel distance threshold for closed eyes

# --- INITIALIZE SERIAL ---
try:
    arduino = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=0.1)
    time.sleep(2)  # Allow Arduino Nano time to reset
    print(f"Successfully connected to Arduino on {SERIAL_PORT}")
except Exception as e:
    print(f"Warning: Could not connect to Arduino on {SERIAL_PORT}. Running in simulation mode.")
    print(f"Error details: {e}")
    arduino = None

# --- INITIALIZE MEDIAPIPE FACE MESH ---
mp_face_mesh = mp.solutions.face_mesh
# refine_landmarks=True maps the irises and eyelids with extreme precision
face_mesh = mp_face_mesh.FaceMesh(
    max_num_faces=1,
    refine_landmarks=True,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

# MediaPipe landmark indices for center-most points of upper and lower eyelids
LEFT_EYE_TOP = 159
LEFT_EYE_BOTTOM = 145
RIGHT_EYE_TOP = 386
RIGHT_EYE_BOTTOM = 374

# --- TRACKING VARIABLES ---
closed_timer_start = None
alarm_active = False

cap = cv2.VideoCapture(0)
if not cap.isOpened():
    print("Error: Could not open webcam.")
    sys.exit()

print("Starting tracking... Press 'q' to quit.")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)  # Mirror effect for intuitive viewing
    h, w, _ = frame.shape
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    results = face_mesh.process(rgb_frame)

    eyes_closed = False
    status_text = "EYES OPEN"
    status_color = (0, 255, 0)  # Green

    if results.multi_face_landmarks:
        for face_landmarks in results.multi_face_landmarks:
            # Extract absolute Y-coordinates (scaled to frame height)
            left_top_y = face_landmarks.landmark[LEFT_EYE_TOP].y * h
            left_bottom_y = face_landmarks.landmark[LEFT_EYE_BOTTOM].y * h
            right_top_y = face_landmarks.landmark[RIGHT_EYE_TOP].y * h
            right_bottom_y = face_landmarks.landmark[RIGHT_EYE_BOTTOM].y * h

            # Calculate the vertical distance between eyelids
            left_eye_dist = abs(left_top_y - left_bottom_y)
            right_eye_dist = abs(right_top_y - right_bottom_y)

            # Check if both eyes are closed
            if left_eye_dist < EYE_CLOSURE_THRESHOLD and right_eye_dist < EYE_CLOSURE_THRESHOLD:
                eyes_closed = True
                status_text = "EYES CLOSED"
                status_color = (0, 0, 255)  # Red
    else:
        # If no landmarks are detected, the face isn't visible in the camera
        eyes_closed = True
        status_text = "FACE NOT DETECTED"
        status_color = (0, 165, 255)  # Orange

    # --- ALARM TIMING LOGIC ---
    if eyes_closed:
        if closed_timer_start is None:
            closed_timer_start = time.time()  # Start the clock
        else:
            elapsed_time = time.time() - closed_timer_start
            if elapsed_time >= DROWSY_THRESHOLD_TIME:
                status_text = "!!! WAKE UP !!!"
                status_color = (0, 0, 255)
                
                if not alarm_active:
                    alarm_active = True
                    if arduino:
                        arduino.write(b'Y')  # Send Trigger to Arduino
    else:
        # Reset timer immediately if eyes open
        closed_timer_start = None
        if alarm_active:
            alarm_active = False
            if arduino:
                arduino.write(b'N')  # Send Clear signal to Arduino

    # --- UI RENDERING ---
    cv2.putText(frame, status_text, (30, 50), cv2.FONT_HERSHEY_DUPLEX, 1.2, status_color, 2)
    
    # Show a visual countdown bar if eyes are closed
    if eyes_closed and closed_timer_start:
        progress = min((time.time() - closed_timer_start) / DROWSY_THRESHOLD_TIME, 1.0)
        bar_width = int(progress * 200)
        cv2.rectangle(frame, (30, 75), (230, 90), (100, 100, 100), 2)
        cv2.rectangle(frame, (30, 75), (30 + bar_width, 90), status_color, -1)

    cv2.imshow('Drowsiness Defense System', frame)
    
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Clean up
if arduino:
    arduino.write(b'N')  # Ensure alarm turns off on exit
    arduino.close()
cap.release()
cv2.destroyAllWindows()