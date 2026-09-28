# PURPOSE: Generate private booking-slip PDF bytes in memory, escaping customer-entered text before ReportLab markup processing.
"""Private, printable booking documents. No payment is implied by a slip."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether
from reportlab.graphics.barcode import code128
from django.utils import timezone

GREEN = colors.HexColor('#5146ac')
INK = colors.HexColor('#29314b')
MUTED = colors.HexColor('#778098')


# Build a printable A4 slip with status, customer, vehicle, schedule and booking-reference barcode.
def booking_pdf(booking):
    output = BytesIO()
    reference = f'PE-{booking.pk:06d}'
    doc = SimpleDocTemplate(output, pagesize=A4, rightMargin=48, leftMargin=48,
                            topMargin=48, bottomMargin=48, title=f'Smart Campus Parking Management System booking {reference}', author='Smart Campus Parking Management System')
    normal = ParagraphStyle('detail', fontName='Helvetica', fontSize=11, leading=16, textColor=INK, wordWrap='CJK')
    muted = ParagraphStyle('muted', parent=normal, fontSize=9, leading=14, textColor=MUTED)
    title = ParagraphStyle('title', parent=normal, fontName='Helvetica-Bold', fontSize=20, leading=26, textColor=GREEN)
    heading = ParagraphStyle('heading', parent=normal, fontName='Helvetica-Bold', fontSize=16, leading=24)
    # Escape values so names and zone labels cannot become ReportLab paragraph markup.
    def para(value, style=normal):
        return Paragraph(escape(str(value)), style)
    story = [para('Smart Campus Parking Management System', title), para('PARKING MADE SIMPLE', muted), Spacer(1, 25),
             para('Your parking booking slip', heading), para(reference, muted), Spacer(1, 18)]
    state = booking.get_status_display().upper()
    status_table = Table([[para('BOOKING STATUS', muted), para(state)]], colWidths=[160, 339])
    status_table.setStyle(TableStyle([('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f1effa')),
                                      ('BOX', (0,0), (-1,-1), .5, colors.HexColor('#e2ddf0')),
                                      ('LEFTPADDING', (0,0), (-1,-1), 16), ('TOPPADDING', (0,0), (-1,-1), 13),
                                      ('BOTTOMPADDING', (0,0), (-1,-1), 13)]))
    story += [status_table, Spacer(1, 20)]
    details = [
        ('Customer', booking.user.get_full_name() or booking.user.username),
        ('Customer access', booking.user.username if booking.user.has_usable_password() else 'Walk-in customer - no login required'),
        ('Email', booking.user.email or '-'),
        ('Vehicle number', booking.vehicle.vehicle_no),
        ('Vehicle type', booking.vehicle.get_vehicle_type_display()),
        ('Parking zone', booking.slot.zone.name),
        ('Slot number', booking.slot.slot_no),
        ('Parking date', booking.booking_date.strftime('%d %B %Y')),
        ('Arrival time', booking.from_time.strftime('%I:%M %p') + ' IST'),
        ('Departure time', booking.to_time.strftime('%I:%M %p') + ' IST'),
        ('Booked on', timezone.localtime(booking.created_at).strftime('%d %b %Y, %I:%M %p IST')),
    ]
    table = Table([[para(label, muted), para(value)] for label, value in details], colWidths=[160, 339], hAlign='LEFT')
    table.setStyle(TableStyle([('VALIGN', (0,0), (-1,-1), 'TOP'), ('LEFTPADDING', (0,0), (-1,-1), 12),
                              ('TOPPADDING', (0,0), (-1,-1), 7), ('BOTTOMPADDING', (0,0), (-1,-1), 7),
                              ('LINEBELOW', (0,0), (-1,-1), .4, colors.HexColor('#e5ece7'))]))
    story += [table, Spacer(1, 22)]
    note = 'Show this slip at the parking gate. Entry is subject to the current booking status and reserved time.'
    if booking.status == 'CANCELLED':
        note = 'CANCELLED BOOKING - This slip is a record only and is not valid for parking entry.'
    elif booking.status == 'COMPLETED':
        note = 'COMPLETED BOOKING - This is a record of your past parking reservation.'
    barcode = code128.Code128(reference, barHeight=30, barWidth=.8, humanReadable=True)
    story.append(KeepTogether([para(note, muted), Spacer(1, 16), barcode]))
    # Draw the same booking-record disclaimer and page number on every PDF page.
    def footer(canvas, document):
        canvas.setFont('Helvetica', 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(48, 28, 'Smart Campus Parking Management System | Booking slip - not a payment receipt')
        canvas.drawRightString(A4[0]-48, 28, f'Page {document.page}')
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return output.getvalue()
