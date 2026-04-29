from flask import Blueprint, render_template

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return render_template('index.html')

@main_bp.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

@main_bp.route('/analysis')
def analysis():
    return render_template('analysis.html')

@main_bp.route('/prediction')
def prediction():
    return render_template('prediction.html')

@main_bp.route('/segmentation')
def segmentation():
    return render_template('segmentation.html')
