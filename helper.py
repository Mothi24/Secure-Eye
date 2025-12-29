from ultralytics import YOLO
import streamlit as st
from alerttwilio import send_alert
import cv2
import yt_dlp
import time as pytime

import settings


def load_model(model_path):
    """
    Loads a YOLO object detection model from the specified model_path.

    Parameters:
        model_path (str): The path to the YOLO model file.

    Returns:
        A YOLO object detection model.
    """
    model = YOLO(model_path)
    return model


def display_tracker_options():
    display_tracker = st.radio("Display Tracker", ('Yes', 'No'))
    is_display_tracker = True if display_tracker == 'Yes' else False
    if is_display_tracker:
        tracker_type = st.radio("Tracker", ("bytetrack.yaml", "botsort.yaml"))
        return is_display_tracker, tracker_type
    return is_display_tracker, None


def _display_detected_frames(conf, model, st_frame, image, is_display_tracking=None, tracker=None):
    """
    Display the detected objects on a video frame using the YOLOv8 model.

    Args:
    - conf (float): Confidence threshold for object detection.
    - model (YoloV8): A YOLOv8 object detection model.
    - st_frame (Streamlit object): A Streamlit object to display the detected video.
    - image (numpy array): A numpy array representing the video frame.
    - is_display_tracking (bool): A flag indicating whether to display object tracking (default=None).

    Returns:
    list: List of detected malicious weapons (empty if none).
    """

    # Resize the image to a standard size
    image = cv2.resize(image, (720, int(720*(9/16))))

    # Display object tracking, if specified
    if is_display_tracking:
        res = model.track(image, conf=conf, persist=True, tracker=tracker)
    else:
        # Predict the objects in the image using the YOLOv8 model
        res = model.predict(image, conf=conf)

    # Check for malicious detections
    detected_weapons = []
    if res[0].boxes is not None and len(res[0].boxes) > 0:
        classes = res[0].boxes.cls.cpu().tolist()
        all_names = [model.names[int(c)] for c in classes]
        malicious_set = {'knife', 'gun', 'handgun', 'pistol', 'rifle', 'sword', 'weapon'}  # Add more weapon classes as needed
        detected_weapons = list(set(name for name in all_names if name.lower() in malicious_set))

    # Plot the detected objects on the video frame
    res_plotted = res[0].plot()
    st_frame.image(res_plotted,
                   caption='Detected Video',
                   channels="BGR",
                   use_column_width=True
                   )
    
    return detected_weapons


def get_youtube_stream_url(youtube_url):
    """Try to get a direct video stream URL from YouTube."""
    ydl_opts = {
    'format': 'bestvideo+bestaudio/best',  # removes strict mp4 restriction
    'quiet': True,
    'noplaylist': True
}

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(youtube_url, download=False)
        return info['url']


def download_youtube_video(youtube_url):
    """Download video locally as fallback."""
    st.sidebar.warning("Streaming failed, downloading video instead...")
    ydl_opts = {
        'format': 'bestvideo+bestaudio/best',
        'outtmpl': 'temp_video.mp4',
        'noplaylist': True,
        'quiet': True
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([youtube_url])
    return "temp_video.mp4"

def play_youtube_video(conf, model):
    source_youtube = st.sidebar.text_input("YouTube Video URL")
    is_display_tracker, tracker = display_tracker_options()

    if st.sidebar.button('Detect Objects'):
        if not source_youtube:
            st.sidebar.error("Please enter a YouTube URL")
            return

        try:
            st.sidebar.info("Extracting video stream URL...")
            try:
                stream_url = get_youtube_stream_url(source_youtube)
                vid_cap = cv2.VideoCapture(stream_url)
                if not vid_cap.isOpened():
                    raise Exception("Streaming not supported, switching to download mode...")
            except:
                video_path = download_youtube_video(source_youtube)
                vid_cap = cv2.VideoCapture(video_path)

            st.sidebar.success("Video ready!")
            st_frame = st.empty()

            while vid_cap.isOpened():
                success, image = vid_cap.read()
                if not success:
                    break

                _display_detected_frames(
                    conf,
                    model,
                    st_frame,
                    image,
                    is_display_tracker,
                    tracker
                )

            vid_cap.release()

        except Exception as e:
            st.sidebar.error(f"An error occurred: {str(e)}")



def play_rtsp_stream(conf, model):
    """
    Plays an rtsp stream. Detects Objects in real-time using the YOLOv8 object detection model.

    Parameters:
        conf: Confidence of YOLOv8 model.
        model: An instance of the `YOLOv8` class containing the YOLOv8 model.

    Returns:
        None

    Raises:
        None
    """
    source_rtsp = st.sidebar.text_input("rtsp stream url:")
    st.sidebar.caption(
        'Example URL: rtsp://admin:12345@192.168.1.210:554/Streaming/Channels/101')
    is_display_tracker, tracker = display_tracker_options()
    if st.sidebar.button('Detect Objects'):
        try:
            vid_cap = cv2.VideoCapture(source_rtsp)
            st_frame = st.empty()
            while (vid_cap.isOpened()):
                success, image = vid_cap.read()
                if success:
                    _display_detected_frames(conf,
                                             model,
                                             st_frame,
                                             image,
                                             is_display_tracker,
                                             tracker
                                             )
                else:
                    vid_cap.release()
                    break
        except Exception as e:
            vid_cap.release()
            st.sidebar.error("Error loading RTSP stream: " + str(e))


def play_webcam(conf, model):
    source_webcam = settings.WEBCAM_PATH
    is_display_tracker, tracker = display_tracker_options()

    if st.sidebar.button('Detect Objects'):
        try:
            vid_cap = cv2.VideoCapture(source_webcam)
            st_frame = st.empty()
            alert_placeholder = st.empty()
            alert_end_time = 0
            last_alert_time = 0  # To prevent spamming alerts

            while vid_cap.isOpened():
                success, image = vid_cap.read()
                if success:
                    current_time = vid_cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                    detected_weapons = _display_detected_frames(
                        conf, model, st_frame, image, is_display_tracker, tracker
                    )

                    if detected_weapons:
                        weapon_str = ', '.join(detected_weapons)
                        alert_msg = f"Alert: {weapon_str} detected at {current_time:.2f} seconds"

                        alert_placeholder.warning(alert_msg)
                        alert_end_time = pytime.time() + 12  

                        #Send Twilio alert (every 30 sec max to avoid spam)
                        if pytime.time() - last_alert_time > 30:
                            # send_alert(weapon_str, current_time)
                            last_alert_time = pytime.time()

                    else:
                        if pytime.time() > alert_end_time:
                            alert_placeholder.empty()
        except Exception as e:
            st.sidebar.error("Error loading video: " + str(e))


def play_stored_video(conf, model):
    """
    Plays a stored video file. Tracks and detects objects in real-time using the YOLOv8 object detection model.

    Parameters:
        conf: Confidence of YOLOv8 model.
        model: An instance of the `YOLOv8` class containing the YOLOv8 model.

    Returns:
        None

    Raises:
        None
    """
    source_vid = st.sidebar.selectbox(
        "Choose a video...", settings.VIDEOS_DICT.keys())

    is_display_tracker, tracker = display_tracker_options()

    with open(settings.VIDEOS_DICT.get(source_vid), 'rb') as video_file:
        video_bytes = video_file.read()
    if video_bytes:
        st.video(video_bytes)

    if st.sidebar.button('Detect Video Objects'):
        try:
            vid_cap = cv2.VideoCapture(
                str(settings.VIDEOS_DICT.get(source_vid)))
            st_frame = st.empty()
            alert_placeholder = st.empty()  # Placeholder for the alert message
            alert_end_time = 0  # Initialize alert end time (system time)
            while (vid_cap.isOpened()):
                success, image = vid_cap.read()
                if success:
                    current_time = vid_cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
                    detected_weapons = _display_detected_frames(conf,
                                                                model,
                                                                st_frame,
                                                                image,
                                                                is_display_tracker,
                                                                tracker
                                                                )
                    if detected_weapons:
                        weapon_str = ', '.join(detected_weapons)
                        alert_msg = f"Alert: {weapon_str} detected at {current_time:.2f} seconds"
                        alert_placeholder.warning(alert_msg)
                        alert_end_time = pytime.time() + 12  # Set/renew alert duration to ~12 seconds (average of 10-15)
                    else:
                        if pytime.time() > alert_end_time:
                            alert_placeholder.empty()
                        # Else: do nothing, keep showing the existing alert
                else:
                    vid_cap.release()
                    break
        except Exception as e:
            st.sidebar.error("Error loading video: " + str(e))