# Wildlife-Human Conflict Detection and IoT-Based Alert System

## 1. Project Overview

The Wildlife-Human Conflict Detection and IoT-Based Alert System is an AI and IoT-based monitoring application designed to detect wild animals and humans using a camera connected to a computer.

The system uses computer vision and deep learning models to process live video and identify wildlife and human presence. When wildlife is detected, the system can activate an alarm, send an email notification containing captured images, and control a warning light through an ESP32 microcontroller and relay module.

The system aims to support early wildlife detection and provide timely warnings to help reduce human-wildlife conflict.

## 2. Features

- Real-time video capture using a camera.
- Live video frame processing using Python and OpenCV.
- Wildlife detection using a custom-trained YOLO model.
- Detection of the following wildlife classes:
  - Elephant
  - Jaguar
  - Leopard
  - Lion
  - Tiger
- Human detection using the YOLOv3 model.
- Bounding boxes and confidence scores for detected objects.
- Audible alarm when wildlife is detected.
- Automated email notifications with captured wildlife images.
- ESP32-based communication through USB serial.
- Automatic warning light control using a relay module.
- Continuous monitoring of the camera feed.

## 3. System Architecture

The project follows the workflow below:

1. The camera captures live video.
2. OpenCV extracts and processes video frames.
3. The custom YOLO model detects wildlife.
4. The YOLOv3 model detects humans.
5. Detection results are displayed on the video feed.
6. When wildlife is detected, the system activates the configured alarm.
7. An email notification is sent with captured wildlife images.
8. A command is transmitted from Python to the ESP32.
9. The ESP32 activates the relay and switches ON the warning light.
10. The system continues monitoring subsequent frames.

## 4. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main application development |
| OpenCV | Camera input and image processing |
| Custom YOLO model | Wildlife detection |
| YOLOv3 | Human detection |
| PySerial | Communication between Python and ESP32 |
| ESP32 | IoT hardware controller |
| Relay module | Warning light switching |
| SMTP | Email notifications |

## 5. Hardware Requirements

- Computer or laptop running Windows.
- One integrated camera or USB webcam.
- ESP32 development board.
- Relay module.
- Warning light.
- USB cable for connecting the ESP32 to the computer.

## 6. Software Requirements

Install the following software:

- Python 3
- Visual Studio Code or another Python IDE.
- Arduino IDE.
- ESP32 board support package for Arduino IDE.
- Required Python libraries.

## 7. Project Directory Structure

Organize the project files as follows:

```text
human wild life conflict detection/
│
├── main.py
│
├── best_hard_negs.pt
│
├── yolo.weights
├── yolo.cfg
├── coco.names
│
├── .env
│
└── README.md
```

**File descriptions:**

| File | Description |
|---|---|
| `main.py` | Main Python application |
| `best_hard_negs.pt` | Custom-trained wildlife detection model |
| `yolo.weights` | YOLOv3 model weights |
| `yolo.cfg` | YOLOv3 configuration file |
| `coco.names` | Object class names used by YOLOv3 |
| `.env` | Stores email credentials and configuration secrets |
| `README.md` | Project documentation |

Keep the model files in the locations expected by the Python application.

## 8. Installation and Setup

### Step 1: Install Python

Download and install Python from:

https://www.python.org/downloads/

Verify the installation:

```bash
python --version
```

### Step 2: Clone or Download the Project

Download the project source code and extract it into a folder.

Alternatively, if the project is hosted on GitHub:

```bash
git clone YOUR_REPOSITORY_URL
```

Navigate to the project directory:

```bash
cd "human wild life conflict detection"
```

### Step 3: Create a Virtual Environment

Create a Python virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### Step 4: Install Required Libraries

Run:

```bash
pip install opencv-python
pip install ultralytics
pip install python-dotenv
pip install pyserial
```

These libraries provide:

- OpenCV for camera access and image processing.
- Ultralytics for loading the custom YOLO wildlife model.
- Python-dotenv for reading environment variables.
- PySerial for communication with the ESP32.

### Step 5: Verify the Installation

Run:

```bash
python -c "import cv2, ultralytics, serial, dotenv; print('All libraries installed successfully')"
```

## 9. Model Configuration

### Wildlife Detection Model

The project uses a custom-trained YOLO model named:

```text
best_hard_negs.pt
```

The model is responsible for detecting:

- Elephant
- Jaguar
- Leopard
- Lion
- Tiger

Place the model file in the project directory or update its path in the Python application.

### Human Detection Model

Human detection is implemented using YOLOv3.

The following files are required:

```text
yolo.weights
yolo.cfg
coco.names
```

Ensure that all three files are available in the locations specified by the Python code.

The human detection module identifies the person class from the YOLOv3 model output.

## 10. Email Configuration

The system uses SMTP to send email notifications when wildlife is detected.

Create a `.env` file in the project directory.

Add the following configuration:

```env
WILDLIFE_EMAIL_FROM=your_email@gmail.com
WILDLIFE_EMAIL_TO=receiver_email@gmail.com
WILDLIFE_EMAIL_PASSWORD=your_gmail_app_password
```

Replace the example values with your actual email configuration.

### Gmail Configuration

1. Open your Google Account settings.
2. Enable two-step verification.
3. Generate a Google App Password if your account supports it.
4. Add the generated app password to the `.env` file.
5. Save the configuration.

**Important:** Never upload your `.env` file or email password to GitHub or share it publicly.

The application uses Gmail SMTP over SSL, normally through port 465.

## 11. ESP32 and Relay Configuration

The ESP32 communicates with the Python application through USB serial communication.

### Hardware Connections

| ESP32 Pin | Component |
|---|---|
| GPIO 23 | Relay IN2 |
| GND | Relay GND |
| USB port | Computer |

The relay module must be powered according to its actual specifications.

### ESP32 Firmware Configuration

Upload the integrated ESP32 program using Arduino IDE.

Configure:

- Board: ESP32 Dev Module.
- Baud rate: 9600.
- Relay control pin: GPIO 23.

The ESP32 receives the following commands:

| Command | Function |
|---|---|
| `1` | Switch relay ON |
| `0` | Switch relay OFF |

The ESP32 controls the relay based on commands received from the Python application.

**Safety:** Verify the relay module's power requirements and contact ratings before connecting the warning light. Mains-voltage wiring should be handled by a qualified electrician.

## 12. Python Serial Configuration

Open the main Python file and verify the serial configuration.

```python
SERIAL_PORT = "COM3"
SERIAL_BAUD_RATE = 9600

IOT_LIGHT_ON_COMMAND = "1"
IOT_LIGHT_OFF_COMMAND = "0"

LIGHT_ON_DURATION_SECONDS = 10.0
```

Change the COM port if the ESP32 is connected through a different port.

### How to Find the COM Port

1. Connect the ESP32 to the computer.
2. Open Windows Device Manager.
3. Expand Ports (COM & LPT).
4. Identify the ESP32 USB-to-serial port.
5. Update `SERIAL_PORT` in the Python application.

**Important:** Close Arduino IDE Serial Monitor before running the Python application because both applications cannot normally access the same serial port simultaneously.

## 13. Camera Configuration

The application uses OpenCV to capture live video.

If using an integrated camera, the camera index is commonly:

```python
cap = cv2.VideoCapture(0)
```

If using a separate USB webcam, identify its camera index by testing the available camera devices.

For example:

```python
cap = cv2.VideoCapture(1)
```

The correct index depends on the computer and connected cameras. Verify the live preview before selecting the camera index.

## 14. Running the Project

Follow these steps to execute the application.

### Step 1: Connect the Hardware

- Connect the camera to the computer.
- Connect the ESP32 to the computer using a USB cable.
- Verify the relay and warning light connections.

### Step 2: Verify the Configuration

Check:

- Wildlife model file.
- YOLOv3 model files.
- `.env` email configuration.
- Camera index.
- ESP32 COM port.
- Serial baud rate.

### Step 3: Activate the Virtual Environment

```bash
venv\Scripts\activate
```

### Step 4: Run the Main Application

Execute:

```bash
python main.py
```

### Step 5: Observe the System

After execution:

1. The camera feed should open.
2. The application should process incoming frames.
3. Wildlife detection results should appear with bounding boxes and labels.
4. Human detection results should appear when a person is detected.
5. When wildlife is detected, the alarm should activate.
6. An email notification should be generated with captured wildlife images.
7. The ESP32 should receive the ON command and activate the relay.
8. The warning light should switch ON.
9. The light should switch OFF according to the configured timing logic after detection ends.

## 15. Troubleshooting

| Problem | Possible Solution |
|---|---|
| Camera not opening | Check the camera connection and camera index. |
| Wildlife model not loading | Verify the `.pt` file path. |
| Human detection not working | Check the YOLOv3 weights, configuration, and class-name files. |
| Email not received | Verify Gmail credentials, App Password, and internet connectivity. |
| ESP32 not connecting | Check the USB cable and COM port. |
| Relay not switching | Check relay power, GPIO 23 connection, firmware, and serial commands. |
| Light not turning ON | Check relay contacts, light power supply, and wiring. |
| Repeated alarm sounds | Review the alarm cooldown and detection event logic. |
| Repeated email notifications | Check the detection event and rearming logic. |

## 16. Security Considerations

- Keep email credentials in the `.env` file.
- Do not commit passwords, tokens, or other secrets to GitHub.
- Use a `.gitignore` file to exclude sensitive configuration files.
- Verify hardware wiring before powering the relay.
- Ensure that the ESP32 receives only valid control commands.

Example `.gitignore`:

```gitignore
venv/
__pycache__/
.env
*.pyc
```

## 17. Limitations

- The current implementation uses one camera connected to one computer.
- Wildlife detection is limited to the classes supported by the custom-trained model.
- Human detection depends on the YOLOv3 model's detection performance.
- Email notifications require an active internet connection.
- ESP32 light control depends on successful USB serial communication.
- Detection accuracy can vary with lighting, camera quality, distance, and environmental conditions.

## 18. Future Enhancements

Possible future improvements include:

- Deployment of cameras at multiple forest locations.
- Centralized monitoring through a forest-office dashboard.
- Wireless communication between field stations and the forest office.
- Remote monitoring and control of IoT devices.
- GPS-based incident location tracking.
- Advanced notification and reporting features.
- Additional wildlife detection classes.

## 19. Conclusion

The Wildlife-Human Conflict Detection and IoT-Based Alert System combines computer vision, deep learning, and IoT hardware to provide an automated wildlife monitoring solution.

The implemented prototype uses a single camera and computer to perform wildlife and human detection. It integrates audible alarms, email notifications, and ESP32-based relay control to activate a warning light when wildlife is detected.

The project demonstrates how AI and IoT technologies can be combined to support wildlife monitoring and help reduce human-wildlife conflict.

---

**Project:** Wildlife-Human Conflict Detection and IoT-Based Alert System  
**Implementation:** Single Camera + Single Computer + ESP32  
**Primary Language:** Python  
**Hardware Controller:** ESP32

## 20. How to Generate a Google App Password for Email Notifications

The project uses Gmail SMTP to send automated email notifications when wildlife is detected. To allow the Python application to send emails securely, a Google App Password is required.

A Google App Password is a 16-character password generated specifically for an application. It is different from the regular Gmail account password.

### Step 1: Open Google Account Settings

1. Open your browser.
2. Visit https://myaccount.google.com/
3. Sign in using the **sender's Gmail account** (the email address from which project notifications will be sent).
4. Open the **Security** section.

### Step 2: Enable 2-Step Verification

1. Under **How you sign in to Google**, select **2-Step Verification**.
2. Click **Get started** or **Turn on 2-Step Verification**.
3. Follow Google's verification instructions.
4. Complete the setup using your phone or another available verification method.

**Note:** Two-Step Verification must be enabled before generating an App Password.

### Step 3: Open the App Passwords Page

1. Visit the following link:

   https://myaccount.google.com/apppasswords

2. Sign in again if Google asks you to verify your identity.
3. The App Passwords page will open if your account is eligible.

### Step 4: Generate an App Password

1. Enter an application name, for example:

   `Wildlife Monitoring System`

2. Click **Create** or **Generate**.
3. Google will generate a 16-character App Password.
4. Copy the generated password immediately and store it securely.

**Important:** Google displays the generated password only at creation time. You cannot view that same password again later. If it is lost, generate a new one.

### Step 5: Configure the App Password in the Project

1. Open the project folder.
2. Locate the `.env` file.
3. Add the sender's Gmail address and the generated App Password.

Example:

```env
WILDLIFE_EMAIL_FROM=sender@gmail.com
WILDLIFE_EMAIL_TO=receiver@gmail.com
WILDLIFE_EMAIL_PASSWORD=your_16_character_app_password
```

Replace the example values with the actual sender email, receiver email, and generated App Password.

**Important:** Use the App Password instead of the normal Gmail account password.

### Step 6: Run and Test Email Notifications

1. Save the `.env` file.
2. Ensure that the Python application loads the environment variables.
3. Run the main Python application.
4. Test the email notification functionality using a wildlife detection event.
5. Check the receiver's inbox and spam folder for the notification.

### Troubleshooting

If the App Password option is unavailable:

- Verify that Two-Step Verification is enabled.
- Check whether the account is managed by a school or organization.
- Check whether Advanced Protection or security-key-only settings restrict App Passwords.
- Refer to Google's official help page.

### Security Precautions

- Never share your App Password with anyone.
- Never upload the `.env` file to GitHub.
- Add `.env` to `.gitignore`.
- Revoke unused App Passwords from Google Account settings.
- If the Google Account password is changed, Google may revoke existing App Passwords, requiring a new one.

**Official Google Documentation:**  
https://support.google.com/accounts/answer/185833

