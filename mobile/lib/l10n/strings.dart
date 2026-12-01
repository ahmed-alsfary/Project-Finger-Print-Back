class S {
  final bool ar;
  const S(this.ar);

  String get appName => ar ? 'بصمة الرمادي' : 'Rumadi Finger';
  String get tagline => ar ? 'نظام الحضور الذكي' : 'Smart attendance';
  String get phone => ar ? 'رقم الهاتف' : 'Phone number';
  String get password => ar ? 'كلمة المرور' : 'Password';
  String get login => ar ? 'تسجيل الدخول' : 'Sign in';
  String get loginHint => ar ? 'أدخل بياناتك للمتابعة' : 'Enter your credentials to continue';
  String get home => ar ? 'الرئيسية' : 'Home';
  String get history => ar ? 'السجل' : 'History';
  String get schedule => ar ? 'الجدول' : 'Schedule';
  String get profile => ar ? 'حسابي' : 'Profile';
  String get checkIn => ar ? 'تسجيل حضور' : 'Check in';
  String get checkOut => ar ? 'تسجيل انصراف' : 'Check out';
  String get todayStatus => ar ? 'حالة اليوم' : "Today's status";
  String get shift => ar ? 'الوردية' : 'Shift';
  String get noShift => ar ? 'لا توجد وردية اليوم' : 'No shift today';
  String get worked => ar ? 'ساعات العمل' : 'Worked';
  String get late => ar ? 'تأخير' : 'Late';
  String get minutes => ar ? 'دقيقة' : 'min';
  String get checkInAt => ar ? 'الحضور' : 'Check-in';
  String get checkOutAt => ar ? 'الانصراف' : 'Check-out';
  String get refresh => ar ? 'تحديث' : 'Refresh';
  String get logout => ar ? 'تسجيل الخروج' : 'Sign out';
  String get language => ar ? 'اللغة' : 'Language';
  String get notifications => ar ? 'الإشعارات' : 'Notifications';
  String get emptyHistory => ar ? 'لا يوجد سجل حضور بعد' : 'No attendance history yet';
  String get emptySchedule => ar ? 'لا يوجد جدول في هذه الفترة' : 'No schedule for this period';
  String get emptyNotifications => ar ? 'لا توجد إشعارات' : 'No notifications';
  String get employeeCode => ar ? 'الرقم الوظيفي' : 'Employee code';
  String get device => ar ? 'الجهاز' : 'Device';
  String get connected => ar ? 'متصل بالخدمة' : 'Connected';
  String get connectionError => ar ? 'تعذر الاتصال بالخادم' : 'Connection error';
  String get loginFailed => ar ? 'فشل تسجيل الدخول' : 'Login failed';
  String get punchOk => ar ? 'تم التسجيل بنجاح' : 'Recorded successfully';
  String get punchFail => ar ? 'تعذر إتمام العملية' : 'Action failed';
  String get locating => ar ? 'جاري تحديد موقعك...' : 'Getting your location...';
  String get gpsOff => ar ? 'فعّل خدمة الموقع من إعدادات الجهاز' : 'Turn on location services';
  String get gpsDenied => ar ? 'يلزم السماح بالوصول للموقع لتسجيل الحضور' : 'Location permission is required';
  String get gpsDeniedForever => ar ? 'إذن الموقع مرفوض نهائياً — افتح الإعدادات' : 'Location permanently denied — open settings';
  String get outsideFence => ar ? 'أنت خارج نطاق موقع العمل المسموح' : 'You are outside the allowed workplace area';
  String get mockLocation => ar ? 'تم رفض موقع مزيف' : 'Mock location is not allowed';
  String get greetingMorning => ar ? 'صباح الخير' : 'Good morning';
  String get greetingAfternoon => ar ? 'مساء الخير' : 'Good afternoon';
  String get greetingEvening => ar ? 'مساء الخير' : 'Good evening';
  String get notCheckedIn => ar ? 'لم يُسجَّل حضور' : 'Not checked in';
  String get checkedIn => ar ? 'تم الحضور' : 'Checked in';
  String get checkedOut => ar ? 'تم الانصراف' : 'Checked out';
  String get lateStatus => ar ? 'متأخر' : 'Late';
  String get loading => ar ? 'جاري التحميل...' : 'Loading...';
  String get showPassword => ar ? 'إظهار' : 'Show';
  String get hidePassword => ar ? 'إخفاء' : 'Hide';
  String get weekAhead => ar ? 'الأسبوع القادم' : 'Upcoming week';
  String get thisMonth => ar ? 'آخر 30 يوماً' : 'Last 30 days';
  String get welcomeBack => ar ? 'مرحباً بعودتك' : 'Welcome back';

  String statusLabel(String? status) {
    switch (status) {
      case 'CheckedIn':
        return checkedIn;
      case 'CheckedOut':
        return checkedOut;
      case 'Late':
        return lateStatus;
      case 'NotCheckedIn':
      default:
        return notCheckedIn;
    }
  }

  String greetingForHour(int hour) {
    if (hour < 12) return greetingMorning;
    if (hour < 17) return greetingAfternoon;
    return greetingEvening;
  }

  String formatMinutes(int? m) {
    final v = m ?? 0;
    final h = v ~/ 60;
    final r = v % 60;
    if (h == 0) return '$r $minutes';
    return ar ? '$h س $r د' : '${h}h ${r}m';
  }
}
