# NCRB Crime Data Analysis & Prediction System

A full-stack machine learning application built with Flask, MySQL, and Scikit-Learn to analyze and predict district-level crime risks based on the NCRB dataset.

### Setup Instructions
1. Initialize the MySQL database using `database.sql`.
2. Configure credentials in `pymysqlpassward.py`.
3. Run `python load_data.py` to populate the historic dataset.
4. Run `train_model.ipynb` to generate the Random Forest `.pkl` files.
5. Run `python app.py` to launch the web server.
6. Access the application at `http://localhost:5000` (Default: admin / admin123).