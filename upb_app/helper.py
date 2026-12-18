import base64
import datetime
import calendar
from zoneinfo import ZoneInfo
from sqlalchemy import and_
from flask import current_app as app
from upb_app import db
from upb_app.models import Foto
import os

weekday_name = ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jum'at", "Sabtu"]
month_name = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
                "Agustus", "September", "Oktober", "November", "Desember"]

def save_foto_terstruktur(
    raw_base64,
    obj_type,
    obj_id,
    keterangan,
    tanggal_obj,
    replace=False,
    origin_last_modified=None
):
    if not raw_base64 or ',' not in raw_base64:
        raise ValueError("Format base64 foto tidak valid")

    header, encoded = raw_base64.split(',', 1)
    f_ext = 'jpg'
    if ':' in header and '/' in header:
        f_ext = header.split(':')[1].split('/')[1].split(';')[0]
        if f_ext == 'jpeg':
            f_ext = 'jpg'

    imgdata = base64.b64decode(encoded)
    sub_folder = os.path.join(
        obj_type,
        tanggal_obj.strftime('%Y'),
        tanggal_obj.strftime('%m')
    )

    foto = None
    if replace:
        foto = Foto.query.filter_by(obj_type=obj_type, obj_id=obj_id).first()

    if foto:
        old_file = os.path.join(app.config['SAVE_DIR'], foto.url)
        if os.path.exists(old_file):
            os.remove(old_file)
        foto.keterangan = keterangan
        if origin_last_modified is not None:
            foto.origin_last_modified = origin_last_modified
    else:
        foto = Foto(
            url="temp",
            obj_type=obj_type,
            obj_id=obj_id,
            keterangan=keterangan,
            origin_last_modified=origin_last_modified
        )
        db.session.add(foto)  # type: ignore
        db.session.flush()  # type: ignore ambil ID foto sebelum commit

    filename = f"{foto.id}.{f_ext}"
    img_file = os.path.join(app.config['UPLOAD_FOLDER'], sub_folder, filename)
    save_file = os.path.join(app.config['SAVE_DIR'], img_file)

    os.makedirs(os.path.dirname(save_file), exist_ok=True)
    with open(save_file, 'wb') as f:
        f.write(imgdata)

    foto.url = img_file
    return foto


def query_with_sampling_range(model, start, end):
    return model.query.filter(and_(model.sampling >= start, model.sampling <= end)).all()


def to_date(datestring):
    """datestring harus berformat yyyy/mm/dd"""
    _date = None
    try:
        (t, b, g) = datestring.split('/')
    except ValueError:
        (t, b, g) = datestring.split('-')
    try:
        _date = datetime.date(int(t), int(b), int(g))
    except ValueError:
        _date = datetime.date(int(g), int(b), int(t))
    return _date


def month_range(date=None):
    ''' input str format (%Y-%m-%d)
    return start of the month, todays date or end of the month, and number of days '''
    now = datetime.datetime.now(tz=ZoneInfo('Asia/Jakarta'))
    date = datetime.datetime.strptime(date, "%Y-%m-%d") if date else now
    start = datetime.datetime.strptime(f"{date.year}-{date.month}-01", "%Y-%m-%d")
    if start.year == now.year and start.month == now.month:
        day = now.day
    else:
        day = calendar.monthrange(start.year, start.month)[1]
    end = start + datetime.timedelta(days=(day-1), hours=23)
    
    if end.day > 15:
        start = start.replace(day=15)

    return start, end, day


def week_range(date=None):
    ''' input str format (%Y-%m-%d)
    return current date, monday of the week and saturday of the week '''
    now = datetime.datetime.now(tz=ZoneInfo('Asia/Jakarta'))
    def_date = date if date else now.strftime("%Y-%m-%d")
    date = datetime.datetime.strptime(def_date, "%Y-%m-%d")

    weekday = int(date.strftime('%w'))
    start = date if weekday == 1 else date - datetime.timedelta(days=weekday-1)
    end = start + datetime.timedelta(days=5)

    return date, start, end


def day_range(date=None):
    ''' input str format (%Y-%m-%d)
    return start of the day and end of the day '''
    now = datetime.datetime.now(tz=ZoneInfo('Asia/Jakarta'))
    def_date = date if date else now.strftime("%Y-%m-%d")
    start = datetime.datetime.strptime(def_date, "%Y-%m-%d")
    end = start + datetime.timedelta(hours=23, minutes=55)

    return start, end


def utc2wib(date):
    ''' date : python datetime object '''
    return date + datetime.timedelta(hours=7)


def wib2utc(date):
    ''' date : python datetime object '''
    return date - datetime.timedelta(hours=7)


def get_current_or_latest(date):
    '''
    date : python datetime object (utc)
    return : the same datetime or current datetime if input is in future
    '''
    now = datetime.datetime.utcnow()
    if date > now:
        return now
    else:
        return date


def get_hari_tanggal(date):
    '''
    date : python datetime object
    return : hari/tanggal bahasa indonesia
    '''
    hari = weekday_name[int(date.strftime("%w"))]
    tanggal = date.strftime("%d")
    bulan = month_name[int(date.strftime("%m")) - 1]
    tahun = date.strftime("%Y")
    return f"{hari}/{tanggal} {bulan} {tahun}"

row2dict = lambda r: {c.name: str(getattr(r, c.name)) for c in r.__table__.columns}