from flask_sqlalchemy import SQLAlchemy

from app.core.database import Base

# Base declarativa centralizada; os modelos herdam de app.core.database.Base.
db = SQLAlchemy(model_class=Base)
