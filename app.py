from flask import Flask , jsonify
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql+psycopg2://postgres:postgres123@localhost:5432/revoshop_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

@app.route('/')
def index():
    return jsonify({'message': 'Flask is connectedn to PostgreSQL database successfully!', 'status': 'success'}), 200

if __name__ == '__main__':
    app.run(debug=True)
