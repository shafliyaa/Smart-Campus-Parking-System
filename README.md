# Smart Campus Parking System (SCPS)
## Backend Integration Documentation

### 1. System Overview

The Smart Campus Parking System (SCPS) integrates computer vision, Python backend processing, Flask API endpoints and a MySQL database to support parking occupancy monitoring and parking enforcement.

The current computer vision integration consists of four main workflows:

1. **Parking Occupancy Integration** – calculates parking slot availability, combines occupancy statistics with anonymous vehicle counts, generates reports and stores them in MySQL.
2. **Synthetic OCR Integration** – demonstrates text recognition using generated sample images and transfers the results through Flask API endpoints into MySQL.
3. **Live Text OCR Integration** – recognises alphabetic text from a separate demonstration card using a webcam, filters recognition results and saves accepted text into MySQL.
4. **Live Vehicle Detection Integration** – detects vehicle categories from a live camera feed and stores anonymous vehicle counts in MySQL.

### 2. System Architecture

#### 2.1 Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python |
| Computer vision | OpenCV |
| Vehicle detection | YOLO |
| Text recognition | EasyOCR |
| Backend framework | Flask |
| Database | MySQL |
| Database connectivity | mysql-connector-python |
| Environment configuration | python-dotenv |

#### 2.2 Backend Architecture

**A. Parking Occupancy Workflow**

1. Image processing prepares an image using grayscale conversion, noise reduction and contrast enhancement.
2. Vehicle detection identifies vehicle categories and produces anonymous vehicle counts.
3. The occupancy module calculates parking slot availability from parking slot records.
4. The integration module combines occupancy statistics and vehicle counts.
5. The report writer generates a JSON report.
6. The database module stores the report in the `parking_occupancy` table.
7. The Flask application retrieves occupancy records for dashboard display.

**B. Synthetic OCR Workflow**

1. The synthetic OCR module generates a sample image containing demonstration text.
2. EasyOCR recognises the generated text and produces a confidence score.
3. The result is submitted to the Flask POST endpoint.
4. Flask validates the submitted data.
5. Valid synthetic results are inserted into the `synthetic_ocr_demo` table.
6. The Flask GET endpoint retrieves the stored records.

**C. Live Text OCR Workflow**

1. The webcam captures frames containing a separate alphabetic demonstration card.
2. EasyOCR recognises the text in the captured frames.
3. The system filters results based on confidence and minimum text length.
4. Repeated recognition is required before accepting a result.
5. Duplicate results are prevented within the same camera session.
6. Accepted text and confidence values are saved into the `live_text_ocr` table.
7. The saved records can be retrieved directly from MySQL.

**D. Live Vehicle Detection Workflow**

1. The webcam captures live video frames.
2. YOLO detects vehicle categories.
3. The system calculates anonymous counts for cars, motorcycles, buses and trucks.
4. The current category counts are periodically saved into the `live_vehicle_detections` table.
5. The camera displays the detected category counts during operation.

The live text OCR demonstration uses a separate alphabetic card and does not process vehicle registration information.

### 3. Main Backend Modules

| Module | Responsibility |
|---|---|
| `image_processing.py` | Image preprocessing, noise reduction and contrast enhancement |
| `vehicle_detection.py` | Detects vehicle categories and returns anonymous counts |
| `vision_pipeline.py` | Coordinates image preprocessing and vehicle detection |
| `parking_occupancy.py` | Calculates occupied and available parking slots |
| `report_writer.py` | Generates JSON occupancy reports |
| `occupancy_integration.py` | Combines occupancy statistics and vehicle counts |
| `occupancy_database.py` | Saves occupancy reports into MySQL |
| `synthetic_ocr.py` | Generates synthetic text images and performs OCR |
| `live_text_ocr.py` | Recognises alphabetic text and filters OCR results |
| `live_text_database.py` | Saves live text OCR results into MySQL |
| `live_text_camera.py` | Coordinates webcam input, OCR processing and database storage |
| `live_vehicle_database.py` | Saves anonymous live vehicle counts into MySQL |
| `live_camera.py` | Coordinates live vehicle detection and camera display |
| `database.py` | Establishes MySQL database connections |
| `app.py` | Provides Flask routes and connects backend functionality |

### 4. Database Integration

The computer vision integrations currently use four relevant database tables.

#### 4.1 `parking_occupancy`

Stores parking occupancy reports.

| Field | Description |
|---|---|
| `report_id` | Unique report identifier |
| `total_slots` | Total number of parking slots |
| `occupied_slots` | Number of occupied slots |
| `available_slots` | Number of available slots |
| `occupancy_percentage` | Calculated occupancy percentage |
| `car_count` | Anonymous detected car count |
| `motorcycle_count` | Anonymous detected motorcycle count |
| `bus_count` | Anonymous detected bus count |
| `truck_count` | Anonymous detected truck count |
| `total_detected_vehicles` | Total anonymous vehicle detections |
| `generated_at` | Report generation timestamp |

#### 4.2 `synthetic_ocr_demo`

Stores synthetic OCR demonstration results.

| Field | Description |
|---|---|
| `demo_id` | Unique demonstration identifier |
| `demonstration_text` | Recognised synthetic text |
| `confidence` | OCR confidence score |
| `status` | Processing status |
| `source` | Data source, restricted to `SYNTHETIC` |
| `created_at` | Record creation timestamp |

#### 4.3 `live_text_ocr`

Stores alphabetic text recognition results from the live webcam demonstration.

| Field | Description |
|---|---|
| `id` | Unique record identifier |
| `detected_text` | Recognised alphabetic demonstration text |
| `confidence` | OCR confidence score |
| `source` | Data source, `LIVE_TEXT_DEMO` |
| `created_at` | Record creation timestamp |
| `vehicle_category` | Nullable vehicle category field |

The live text OCR module validates the recognised text and confidence before inserting records into this table.

#### 4.4 `live_vehicle_detections`

Stores anonymous vehicle-category counts from live camera detection.

| Field | Description |
|---|---|
| `id` | Unique record identifier |
| `car_count` | Detected car count |
| `motorcycle_count` | Detected motorcycle count |
| `bus_count` | Detected bus count |
| `truck_count` | Detected truck count |
| `total_detected` | Total detected vehicle count |
| `source` | Detection source |
| `created_at` | Record creation timestamp |

This table stores aggregate category counts rather than individual vehicle identities.

### 5. Flask API Integration

The Flask application provides endpoints for synthetic OCR and occupancy dashboard functionality.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/synthetic-ocr` | Validates and saves synthetic OCR results |
| GET | `/api/synthetic-ocr` | Retrieves saved synthetic OCR records |
| GET | `/occupancy` | Displays the latest occupancy report and report history |

#### POST Processing

The synthetic OCR POST endpoint validates:
- Required JSON fields.
- Synthetic data source.
- Successful processing status.
- Non-empty demonstration text.
- Maximum text length of 100 characters.
- Confidence values between 0 and 1.

Valid data is inserted into MySQL. Invalid input receives an HTTP 400 response, while database errors receive a controlled HTTP 500 response.

#### GET Processing

The synthetic OCR GET endpoint retrieves stored records in descending order of their demonstration ID.

It also converts database confidence values and timestamps into JSON-compatible formats.

The occupancy dashboard retrieves stored occupancy reports and displays the latest statistics and historical records.

**Note:** Live Text OCR and Live Vehicle Detection currently save their results directly through their respective Python database modules rather than through dedicated Flask API endpoints.

### 6. Testing and Verification

The following integration tests and manual verification activities have been completed.

| Test area | Result |
|---|---|
| Synthetic OCR generation | Passed |
| Flask POST integration | Passed |
| Flask GET integration | Passed |
| MySQL insertion | Passed |
| Database record retrieval | Passed |
| Invalid input validation | Passed |
| Confidence boundary validation | Passed |
| Text length validation | Passed |
| Empty database retrieval | Passed |
| Database error handling | Passed |
| Full synthetic OCR integration | Passed |
| Live text OCR recognition | Passed |
| Live text confidence filtering | Passed |
| Repeated recognition filtering | Passed |
| Live text MySQL insertion | Passed |
| Live text database retrieval | Passed |
| Live vehicle detection | Passed |
| Live vehicle count database insertion | Passed |
| Occupancy report integration | Passed |
| Occupancy dashboard history retrieval | Passed |

#### 6.1 Synthetic OCR Integration Result

The integration test produced:

- Demonstration text: `DEMO123`
- Confidence: `0.91`
- Status: `SUCCESS`
- Source: `SYNTHETIC`
- POST response: HTTP 200
- GET response: HTTP 200
- Database record ID: `30005`

#### 6.2 Live Text OCR Integration Result

The live webcam demonstration successfully recognised and stored:

| Demonstration text | Confidence | Record ID |
|---|---:|---:|
| SOFTWARE | 0.99 | 30001 |
| ENGINEERING | 0.98 | 30002 |
| DEMONSTRATION | 1.00 | 30003 |
| HELLO SCPS | 0.98 | 30004 |

All four records were subsequently retrieved from the `live_text_ocr` table.

This confirms that the live text OCR workflow successfully connects webcam input, EasyOCR processing, result filtering and MySQL storage.

#### 6.3 Live Vehicle Detection Integration Result

The live camera module successfully:
- Accessed the webcam.
- Detected vehicle categories.
- Displayed anonymous category counts.
- Inserted detection records into MySQL.

Database insertion was verified through generated record IDs and subsequent database checks.

#### 6.4 Occupancy Integration Result

The occupancy integration successfully:
- Calculated total, occupied and available parking slots.
- Combined occupancy statistics with anonymous vehicle counts.
- Generated JSON reports.
- Saved reports into MySQL.
- Displayed report history through the Flask dashboard.

### 7. Current Implementation Scope and Limitations

The current implementation demonstrates the integration of computer vision and backend database functionality.

However, the following distinctions are important:

1. Occupancy reports use parking slot records and anonymous vehicle counts. Vehicle detection counts are not equivalent to individual parking slot occupancy.
2. The synthetic OCR workflow uses generated demonstration images.
3. The live text OCR workflow uses a separate alphabetic demonstration card and is not an operational vehicle registration recognition system.
4. Live vehicle detection stores category counts, not unique vehicle identities.
5. Live camera detection records are sampled observations and should not be interpreted as unique vehicle totals.
6. Successful integration tests verify the implemented software workflow, not the accuracy of a complete real-world parking deployment.
7. Additional authentication, access control, pagination, data retention policies and deployment security measures would be required before production deployment.

### 8. Conclusion

The SCPS backend successfully integrates Python-based computer vision processing, Flask API communication and MySQL database storage.

The parking occupancy integration demonstrates how parking availability statistics and anonymous vehicle counts can be combined and stored for dashboard reporting.

The synthetic and live text OCR demonstrations establish text recognition, confidence filtering, backend processing and database storage capabilities. Meanwhile, the live vehicle detection module demonstrates how anonymous vehicle-category counts can be collected and stored through a webcam-based workflow.

Together, these implementations establish the computer vision and backend integration foundation for the Smart Campus Parking System.