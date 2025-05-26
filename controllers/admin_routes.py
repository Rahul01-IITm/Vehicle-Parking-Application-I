from app import app
from flask import render_template,request,redirect, url_for, flash
from controllers.rbac import  user_required,adminlogin_required
from models import db, User 


# @app.route('/',methods=['GET','POST'])
# def index():
#     return render_template('index.html')