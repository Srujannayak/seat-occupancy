# Seat Occupancy Detection System

An AI-powered system designed for real-time monitoring and analysis of seat occupancy. This project uses deep learning models (YOLOv11) to detect humans and track seat status, providing valuable demographic and behavioral analytics through a modern web dashboard.

## 🚀 Features

- **Real-time Occupancy Tracking**: Automated detection of "Occupied" vs. "Empty" seats using live video feeds or recorded files.
- **Demographic Analytics**: Integrated gender detection to provide insights into user demographics.
- **Interactive Dashboard**: A modern React-based interface with live stream visualization and occupancy statistics.
- **Historical Reports**: View and analyze occupancy trends over time with dynamic charts.
- **Configurable Zones**: Define and manage seat layouts through a flexible JSON configuration.

## 🛠️ Technology Stack

### Backend
- **Core**: Python 3.x
- **API Framework**: FastAPI
- **Computer Vision**: OpenCV, Ultralytics YOLOv11
- **Database**: SQLite with SQLAlchemy ORM
- **Processing**: Multi-threaded video processing for low-latency detection

### Frontend
- **Framework**: React (Vite)
- **Styling**: Modern Vanilla CSS
- **Data Visualization**: Recharts
- **Icons**: Lucide React
- **API Client**: Axios

## 📋 Installation & Setup

### Prerequisites
- Python 3.8+
- Node.js 16+
- GPU recommended for real-time YOLO processing

### Backend Setup
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the server:
   ```bash
   python main.py
   ```

### Frontend Setup
1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the development server:
   ```bash
   npm run dev
   ```

## 📂 Project Structure

```text
seat_occupancy_system/
├── backend/            # FastAPI Backend
│   ├── api/            # API Routes and Schemas
│   ├── core/           # YOLO Detection & Logic Engine
│   ├── db/             # Models and Database Logic
│   └── main.py         # Entry point
├── frontend/           # React Frontend (Vite)
│   ├── src/            # Components, Hooks, and Styles
│   └── public/         # Static Assets
├── training_data/      # Data used for model fine-tuning
├── occupancy.db        # SQLite Database
└── README.md           # Project Documentation
```

## 📖 Usage
- Access the dashboard at `http://localhost:5173` (by default).
- The API documentation is available at `http://localhost:8000/docs`.
- Configure seats in `backend/seat_config.json`.

## 📄 License
This project is licensed under the MIT License - see the LICENSE file for details.
