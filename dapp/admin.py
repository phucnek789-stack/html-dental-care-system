from flask_admin import Admin, AdminIndexView, BaseView, expose
from flask_admin.contrib.sqla import ModelView
from flask_login import current_user, logout_user
from flask import redirect, request, flash
from wtforms import FloatField
from wtforms.validators import NumberRange
from dapp import app, db, dao
from dapp.models import NguoiDung, UserRole, DichVu, Thuoc, LichKham, HoaDon, PhieuDieuTri, ChiTietDonThuoc
from datetime import datetime

class MyAdminIndexView(AdminIndexView):
    @expose('/')
    def index(self):
        return self.render('admin/index.html')

    def is_accessible(self) -> bool:
        return current_user.is_authenticated and current_user.vaiTro == UserRole.ADMIN

    def inaccessible_callback(self, name, **kwargs):
        return redirect('/')


admin = Admin(app=app, name="Nha Khoa PAC - Admin", index_view=MyAdminIndexView())


class AdminView(ModelView):
    def is_accessible(self) -> bool:
        return current_user.is_authenticated and current_user.vaiTro == UserRole.ADMIN

    def inaccessible_callback(self, name, **kwargs):
        return redirect('/')


class BaseAdminView(BaseView):
    def is_accessible(self) -> bool:
        return current_user.is_authenticated and current_user.vaiTro == UserRole.ADMIN

    def inaccessible_callback(self, name, **kwargs):
        return redirect('/')


class ThuocView(AdminView):
    column_list = ['id', 'tenThuoc', 'donViTinh', 'donGia', 'soLuongTon', 'hanSuDung', 'active']
    form_columns = ['tenThuoc', 'donViTinh', 'donGia', 'soLuongTon', 'hanSuDung', 'active']
    form_overrides = {'donGia': FloatField}
    form_args = {
        'donGia': {
            'validators': [NumberRange(min=0, message='Đơn giá không được là số âm!')]
        },
        'soLuongTon': {
            'validators': [NumberRange(min=0, message='Số lượng tồn không được là số âm!')]
        }
    }
    column_searchable_list = ['id', 'tenThuoc']
    column_filters = ['donGia', 'soLuongTon', 'active', 'hanSuDung']
    can_export = True
    export_types = ['xlsx']
    edit_modal = True
    column_labels = {
        'tenThuoc': 'Tên thuốc',
        'donViTinh': 'Đơn vị tính',
        'donGia': 'Đơn giá',
        'soLuongTon': 'Tồn kho',
        'hanSuDung': 'Hạn sử dụng',
        'active': 'Còn sử dụng'
    }

    def delete_model(self, model):
        da_ke = ChiTietDonThuoc.query.filter_by(thuoc_id=model.id).first()
        if da_ke:
            flash(
                f'Không thể xóa "{model.tenThuoc}" vì đã được kê trong đơn thuốc! Vui lòng bỏ tích "Còn sử dụng" để chuyển sang trạng thái Ngừng sử dụng.',
                'warning')
            return False

        try:
            self.session.delete(model)
            self.session.commit()
            return True
        except Exception as ex:
            self.session.rollback()
            flash(f'Xóa thuốc thất bại: {str(ex)}', 'danger')
            return False

class DichVuView(AdminView):
    column_list = ['id', 'tenDichVu', 'donGia', 'moTa']
    form_columns = ['tenDichVu', 'donGia', 'moTa']
    form_overrides = {'donGia': FloatField}
    form_args = {
        'donGia': {
            'validators': [NumberRange(min=0, message='Đơn giá dịch vụ không được là số âm!')]
        }
    }
    column_searchable_list = ['tenDichVu']
    column_filters = ['donGia']
    edit_modal = True
    column_labels = {
        'tenDichVu': 'Tên dịch vụ',
        'donGia': 'Đơn giá',
        'moTa': 'Mô tả'
    }

class StatsView(BaseAdminView):
    @expose('/')
    def index(self):
        year = request.args.get('year', datetime.now().year, type=int)
        month_stats = dao.stats_revenue_by_month(year=year)
        doctor_stats = dao.stats_revenue_by_doctor()
        return self.render('admin/stats.html',
                           month_stats=month_stats,
                           doctor_stats=doctor_stats,
                           selected_year=year)

class NguoiDungView(AdminView):
    column_exclude_list = ['matKhau']
    column_searchable_list = ['ho', 'ten', 'soDienThoai', 'email', 'tenDangNhap']
    column_filters = ['vaiTro', 'ho', 'ten']
    edit_modal = True
    column_labels = {
        'ho': 'Họ',
        'ten': 'Tên',
        'soDienThoai': 'Số điện thoại',
        'email': 'Email',
        'tenDangNhap': 'Tên đăng nhập',
        'matKhau': 'Mật khẩu',
        'vaiTro': 'Vai trò',
    }

    def on_model_delete(self, model):
        LichKham.query.filter_by(benhNhan_id=model.id).update({'benhNhan_id': None})
        PhieuDieuTri.query.filter_by(benhNhan_id=model.id).update({'benhNhan_id': None})

class LichKhamView(AdminView):
    column_labels = {
        'bacSi': 'Bác sĩ',
        'benhNhan': 'Bệnh nhân',
        'hoTen': 'Họ tên',
        'soDienThoai': 'Số điện thoại',
        'ngayKham': 'Ngày khám',
        'khungGio': 'Khung giờ',
        'lyDoKham': 'Lý do khám',
        'trangThai': 'Trạng thái',
    }

class HoaDonView(AdminView):
    column_labels = {
        'ngayThanhToan': 'Ngày thanh toán',
        'tongTienDichVu': 'Tổng tiền dịch vụ',
        'tongTienThuoc': 'Tổng tiền thuốc',
        'vat': 'VAT',
        'tongThanhToan': 'Tổng thanh toán',
        'phieuDieuTri': 'Phiếu điều trị',
    }

class LogoutView(BaseAdminView):
    @expose('/')
    def index(self):
        logout_user()
        return redirect('/')

admin.add_view(NguoiDungView(NguoiDung, db.session, name='Người dùng'))
admin.add_view(DichVuView(DichVu, db.session, name='Dịch vụ'))
admin.add_view(ThuocView(Thuoc, db.session, name='Danh mục thuốc'))
admin.add_view(LichKhamView(LichKham, db.session, name='Lịch khám'))
admin.add_view(HoaDonView(HoaDon, db.session, name='Hóa đơn'))
admin.add_view(StatsView(name='Báo cáo doanh thu'))
admin.add_view(LogoutView(name='Đăng xuất'))