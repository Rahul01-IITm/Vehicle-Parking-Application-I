# from functools import wraps
# from flask import session, redirect, url_for, flash

# def user_required(func):
#     @wraps(func)
#     def inner(*args, **kwargs):
#         if "id" in session and "role" in session:
#             return func (*args, **kwargs)
#         else:
#             flash("Please log in to access this page.","info")
#             return redirect(url_for("login"))
#     return inner

# def adminlogin_required(func):
#     @wraps(func)
#     def inner(*args, **kwargs):
#         if "id" not in session or "role" not in session:
#             flash("please log in to access this page.","info")
#             return redirect(url_for("login"))
#         if session.get("role") != "admin":
#             flash("you are not authorized to access this page.")
#             if session.get("role") == "user":
#                 return redirect(url_for("user_dashboard"))
#             else:
#                 return redirect(url_for("layout"))
#         return func(*args, **kwargs)
#     return inner