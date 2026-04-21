import csv
import os
from typing import List, Dict, Any, Optional


class ImportExportManager:
    def __init__(self, db_manager):
        self.db = db_manager

    def export_to_csv(self, file_path: str, contacts: List[Dict] = None) -> bool:
        if contacts is None:
            contacts = self.db.get_all_contacts()

        if not contacts:
            return False

        fieldnames = ['姓名', '电话', '手机', '邮箱', '地址', '公司', '职位', '生日', '备注', '分组']

        try:
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                writer.writeheader()

                for contact in contacts:
                    writer.writerow({
                        '姓名': contact.get('name', ''),
                        '电话': contact.get('phone', ''),
                        '手机': contact.get('mobile', ''),
                        '邮箱': contact.get('email', ''),
                        '地址': contact.get('address', ''),
                        '公司': contact.get('company', ''),
                        '职位': contact.get('position', ''),
                        '生日': contact.get('birthday', ''),
                        '备注': contact.get('note', ''),
                        '分组': contact.get('groups', '')
                    })

            return True
        except Exception as e:
            raise e

    def export_to_txt(self, file_path: str, contacts: List[Dict] = None) -> bool:
        if contacts is None:
            contacts = self.db.get_all_contacts()

        if not contacts:
            return False

        try:
            with open(file_path, 'w', encoding='utf-8') as txtfile:
                for i, contact in enumerate(contacts, 1):
                    txtfile.write(f"{'='*40}\n")
                    txtfile.write(f"联系人 {i}\n")
                    txtfile.write(f"{'='*40}\n")
                    txtfile.write(f"姓名: {contact.get('name', '')}\n")
                    if contact.get('phone'):
                        txtfile.write(f"电话: {contact.get('phone', '')}\n")
                    if contact.get('mobile'):
                        txtfile.write(f"手机: {contact.get('mobile', '')}\n")
                    if contact.get('email'):
                        txtfile.write(f"邮箱: {contact.get('email', '')}\n")
                    if contact.get('address'):
                        txtfile.write(f"地址: {contact.get('address', '')}\n")
                    if contact.get('company'):
                        txtfile.write(f"公司: {contact.get('company', '')}\n")
                    if contact.get('position'):
                        txtfile.write(f"职位: {contact.get('position', '')}\n")
                    if contact.get('birthday'):
                        txtfile.write(f"生日: {contact.get('birthday', '')}\n")
                    if contact.get('note'):
                        txtfile.write(f"备注: {contact.get('note', '')}\n")
                    if contact.get('groups'):
                        txtfile.write(f"分组: {contact.get('groups', '')}\n")
                    txtfile.write(f"\n")

            return True
        except Exception as e:
            raise e

    def export_to_excel(self, file_path: str, contacts: List[Dict] = None) -> bool:
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
        except ImportError:
            raise ImportError("请先安装 openpyxl: pip install openpyxl")

        if contacts is None:
            contacts = self.db.get_all_contacts()

        if not contacts:
            return False

        try:
            wb = Workbook()
            ws = wb.active
            ws.title = "通讯录"

            headers = ['姓名', '电话', '手机', '邮箱', '地址', '公司', '职位', '生日', '备注', '分组']
            header_font = Font(bold=True, size=12)
            header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            header_font_white = Font(bold=True, size=12, color="FFFFFF")
            center_alignment = Alignment(horizontal='center', vertical='center')

            for col, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col, value=header)
                cell.font = header_font_white
                cell.fill = header_fill
                cell.alignment = center_alignment

            for row_idx, contact in enumerate(contacts, 2):
                ws.cell(row=row_idx, column=1, value=contact.get('name', '')).alignment = center_alignment
                ws.cell(row=row_idx, column=2, value=contact.get('phone', '')).alignment = center_alignment
                ws.cell(row=row_idx, column=3, value=contact.get('mobile', '')).alignment = center_alignment
                ws.cell(row=row_idx, column=4, value=contact.get('email', '')).alignment = center_alignment
                ws.cell(row=row_idx, column=5, value=contact.get('address', '')).alignment = center_alignment
                ws.cell(row=row_idx, column=6, value=contact.get('company', '')).alignment = center_alignment
                ws.cell(row=row_idx, column=7, value=contact.get('position', '')).alignment = center_alignment
                ws.cell(row=row_idx, column=8, value=contact.get('birthday', '')).alignment = center_alignment
                ws.cell(row=row_idx, column=9, value=contact.get('note', '')).alignment = center_alignment
                ws.cell(row=row_idx, column=10, value=contact.get('groups', '')).alignment = center_alignment

            for col in range(1, len(headers) + 1):
                ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = 15

            wb.save(file_path)
            return True
        except Exception as e:
            raise e

    def import_from_csv(self, file_path: str) -> Dict[str, Any]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        imported_count = 0
        failed_count = 0
        errors = []

        try:
            with open(file_path, 'r', encoding='utf-8-sig') as csvfile:
                reader = csv.DictReader(csvfile)

                for row_num, row in enumerate(reader, 2):
                    try:
                        contact_data = self._parse_contact_from_row(row)
                        
                        group_ids = []
                        group_names = row.get('分组', '').strip()
                        if group_names:
                            for group_name in group_names.split(','):
                                group_name = group_name.strip()
                                if group_name:
                                    group = self.db.get_group_by_name(group_name)
                                    if group:
                                        group_ids.append(group['id'])

                        self.db.add_contact(contact_data, group_ids if group_ids else None)
                        imported_count += 1
                    except Exception as e:
                        failed_count += 1
                        errors.append(f"第 {row_num} 行: {str(e)}")

            return {
                'success': True,
                'imported': imported_count,
                'failed': failed_count,
                'errors': errors
            }
        except Exception as e:
            return {
                'success': False,
                'imported': imported_count,
                'failed': failed_count,
                'errors': [str(e)]
            }

    def import_from_excel(self, file_path: str) -> Dict[str, Any]:
        try:
            from openpyxl import load_workbook
        except ImportError:
            raise ImportError("请先安装 openpyxl: pip install openpyxl")

        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")

        imported_count = 0
        failed_count = 0
        errors = []

        try:
            wb = load_workbook(file_path)
            ws = wb.active

            headers = {}
            for col in range(1, ws.max_column + 1):
                header_value = ws.cell(row=1, column=col).value
                if header_value:
                    headers[header_value] = col

            for row_num in range(2, ws.max_row + 1):
                try:
                    row = {}
                    for header, col in headers.items():
                        row[header] = ws.cell(row=row_num, column=col).value

                    contact_data = self._parse_contact_from_row(row)

                    group_ids = []
                    group_names = row.get('分组', '')
                    if group_names:
                        for group_name in str(group_names).split(','):
                            group_name = group_name.strip()
                            if group_name:
                                group = self.db.get_group_by_name(group_name)
                                if group:
                                    group_ids.append(group['id'])

                    self.db.add_contact(contact_data, group_ids if group_ids else None)
                    imported_count += 1
                except Exception as e:
                    failed_count += 1
                    errors.append(f"第 {row_num} 行: {str(e)}")

            return {
                'success': True,
                'imported': imported_count,
                'failed': failed_count,
                'errors': errors
            }
        except Exception as e:
            return {
                'success': False,
                'imported': imported_count,
                'failed': failed_count,
                'errors': [str(e)]
            }

    def _parse_contact_from_row(self, row: Dict) -> Dict[str, Any]:
        contact_data = {
            'name': '',
            'phone': '',
            'mobile': '',
            'email': '',
            'address': '',
            'company': '',
            'position': '',
            'birthday': '',
            'note': ''
        }

        mapping = {
            'name': ['姓名', 'name', 'Name', 'NAME'],
            'phone': ['电话', '固定电话', 'phone', 'Phone', 'PHONE'],
            'mobile': ['手机', '手机号码', 'mobile', 'Mobile', 'MOBILE', 'cell', 'Cell'],
            'email': ['邮箱', '电子邮件', 'email', 'Email', 'EMAIL', 'e-mail', 'E-mail'],
            'address': ['地址', '住址', 'address', 'Address', 'ADDRESS'],
            'company': ['公司', '公司名称', 'company', 'Company', 'COMPANY'],
            'position': ['职位', '职务', 'position', 'Position', 'POSITION'],
            'birthday': ['生日', '出生日期', 'birthday', 'Birthday', 'BIRTHDAY'],
            'note': ['备注', '注释', 'note', 'Note', 'NOTE']
        }

        for field, possible_keys in mapping.items():
            for key in possible_keys:
                if key in row and row[key]:
                    value = row[key]
                    if value is not None:
                        contact_data[field] = str(value).strip()
                    break

        if not contact_data['name']:
            raise ValueError("缺少姓名信息")

        return contact_data

    def get_import_template(self, file_path: str, format_type: str = 'excel') -> bool:
        sample_contacts = [
            {
                'name': '张三',
                'phone': '010-12345678',
                'mobile': '13800138001',
                'email': 'zhangsan@example.com',
                'address': '北京市朝阳区',
                'company': '科技有限公司',
                'position': '经理',
                'birthday': '1990-01-01',
                'note': '重要客户',
                'groups': '客户,朋友'
            },
            {
                'name': '李四',
                'phone': '',
                'mobile': '13900139002',
                'email': 'lisi@example.com',
                'address': '上海市浦东新区',
                'company': '',
                'position': '',
                'birthday': '',
                'note': '',
                'groups': '家人'
            }
        ]

        if format_type == 'excel':
            return self.export_to_excel(file_path, sample_contacts)
        elif format_type == 'csv':
            return self.export_to_csv(file_path, sample_contacts)
        else:
            raise ValueError(f"不支持的格式: {format_type}")
