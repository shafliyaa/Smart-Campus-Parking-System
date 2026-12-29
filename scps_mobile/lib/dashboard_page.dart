import 'dart:async';
import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:url_launcher/url_launcher.dart';
import 'profile_page.dart';
import 'main.dart';
import 'payment_page.dart';
import 'notifications_page.dart';

// Palet Warna Baharu
class ScpsColors {
  static const nightBordeaux = Color(0xFF461220);
  static const burntRose = Color(0xFF8C2F39);
  static const dustyMauve = Color(0xFFB23A48);
  static const powderBlush = Color(0xFFFCB9B2);
  static const peachFuzz = Color(0xFFFED0BB);
  static const bgSoft = Color(0xFFFFF8F6);
}

class DashboardPage extends StatefulWidget {
  final Map<String, dynamic> user;

  const DashboardPage({super.key, required this.user});

  @override
  State<DashboardPage> createState() => _DashboardPageState();
}

class _DashboardPageState extends State<DashboardPage> {
  // Ganti URL ni kalau guna Cloudflare Tunnel untuk test di phone
  final String _baseUrl = 'http://127.0.0.1:5000';

  Timer? _refreshTimer;

  int studentTotal = 6;
  int studentAvailable = 4;
  int studentOccupied = 2;

  int staffTotal = 4;
  int staffAvailable = 2;
  int staffOccupied = 2;

  bool hasUnpaidViolation = false;
  int _selectedIndex = 0;

  @override
  void initState() {
    super.initState();
    _fetchParkingData();
    // Auto-update dari DB setiap 5 saat
    _refreshTimer = Timer.periodic(
      const Duration(seconds: 5),
      (_) => _fetchParkingData(),
    );
  }

  @override
  void dispose() {
    _refreshTimer?.cancel();
    super.dispose();
  }

  Future<void> _openCampusMap() async {
    final role = (widget.user['role'] ?? 'Student').toString().trim();
    final mode = Uri.encodeComponent(role);
    final uri = Uri.parse('$_baseUrl/campus-map?mode=$mode');
    if (await canLaunchUrl(uri)) {
      await launchUrl(uri, mode: LaunchMode.externalApplication);
    } else {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Tidak dapat membuka halaman Campus Map.'),
          backgroundColor: ScpsColors.dustyMauve,
        ),
      );
    }
  }

  Future<void> _fetchParkingData() async {
    try {
      final res = await http.get(Uri.parse('$_baseUrl/api/campus-map'));
      if (res.statusCode == 200) {
        final Map<String, dynamic> data = jsonDecode(res.body);

        int sAvail = 0, sOcc = 0, stAvail = 0, stOcc = 0;

        data.forEach((zoneName, info) {
          final role = (info['role'] ?? '').toString();
          final avail = (info['available'] ?? 0) as int;
          final occ = (info['occupied'] ?? 0) as int;

          if (role == 'Student') {
            sAvail += avail;
            sOcc += occ;
          } else if (role == 'Staff') {
            stAvail += avail;
            stOcc += occ;
          }
        });

        if (mounted) {
          setState(() {
            studentAvailable = sAvail;
            studentOccupied = sOcc;
            studentTotal = sAvail + sOcc;
            staffAvailable = stAvail;
            staffOccupied = stOcc;
            staffTotal = stAvail + stOcc;
          });
        }
      }

      // Semak status violation berdasarkan plat kenderaan pengguna
      final rawPlate = (widget.user['plate'] ?? '').toString().trim();
      if (rawPlate.isNotEmpty) {
        final plate = Uri.encodeComponent(rawPlate);
        final violRes = await http.get(
          Uri.parse('$_baseUrl/api/violation-status?plate=$plate'),
        );
        if (violRes.statusCode == 200) {
          final violData = jsonDecode(violRes.body);
          if (mounted) {
            setState(() {
              hasUnpaidViolation = violData['has_unpaid_violation'] == true;
            });
          }
        }
      }
    } catch (_) {
      // Kekalkan nilai default jika backend belum dapat dicapai
    }
  }

  void _onNavTap(int index) {
    if (index == 3) {
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => ProfilePage(user: widget.user),
        ),
      );
      return;
    }

    if (index == 1) {
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => PaymentPage(user: widget.user),
        ),
      );
      return;
    }

    if (index == 2) {
  Navigator.push(
    context,
    MaterialPageRoute(
      builder: (_) => NotificationsPage(user: widget.user),
    ),
  );
  return;
}

    setState(() => _selectedIndex = index);
  }

  @override
  Widget build(BuildContext context) {
    final fullName = (widget.user['name'] ?? 'User').toString();
    final firstName = fullName.split(' ').first;
    final role = (widget.user['role'] ?? 'Student').toString();
    final faculty =
        (widget.user['faculty'] ?? 'School of Computer Sciences').toString();
    final plate = widget.user['plate'];
    final avatarLetter = fullName.isNotEmpty ? fullName[0].toUpperCase() : 'U';

    return Scaffold(
      backgroundColor: ScpsColors.bgSoft,
      appBar: AppBar(
        backgroundColor: ScpsColors.nightBordeaux,
        foregroundColor: Colors.white,
        elevation: 0,
        title: const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'SCPS Dashboard',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
            Text(
              'Smart Campus Parking Management',
              style: TextStyle(fontSize: 11, color: ScpsColors.peachFuzz),
            ),
          ],
        ),
        actions: [
          IconButton(
            tooltip: 'Logout',
            icon: const Icon(Icons.logout_rounded),
            onPressed: () {
              Navigator.pushAndRemoveUntil(
                context,
                MaterialPageRoute(builder: (_) => const LoginPage()),
                (route) => false,
              );
            },
          ),
        ],
      ),
      body: RefreshIndicator(
        color: ScpsColors.burntRose,
        onRefresh: _fetchParkingData,
        child: SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // User Mini Header
              Row(
                children: [
                  CircleAvatar(
                    radius: 20,
                    backgroundColor: ScpsColors.powderBlush,
                    child: Text(
                      avatarLetter,
                      style: const TextStyle(
                        color: ScpsColors.nightBordeaux,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          fullName,
                          style: const TextStyle(
                            fontSize: 14,
                            fontWeight: FontWeight.bold,
                            color: ScpsColors.nightBordeaux,
                          ),
                          overflow: TextOverflow.ellipsis,
                        ),
                        Text(
                          role,
                          style: const TextStyle(
                            fontSize: 12,
                            color: ScpsColors.burntRose,
                          ),
                        ),
                      ],
                    ),
                  ),
                ],
              ),

              const SizedBox(height: 16),

              // VEHICLE REGISTRATION ALERT (jika tiada plat)
              if (plate == null || plate.toString().isEmpty) ...[
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: ScpsColors.powderBlush.withValues(alpha: 0.45),
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(color: ScpsColors.dustyMauve),
                  ),
                  child: Row(
                    children: [
                      const Icon(Icons.warning_amber_rounded,
                          color: ScpsColors.nightBordeaux),
                      const SizedBox(width: 10),
                      const Expanded(
                        child: Text(
                          "Don't forget to register your vehicle!",
                          style: TextStyle(
                            color: ScpsColors.nightBordeaux,
                            fontWeight: FontWeight.w600,
                            fontSize: 13,
                          ),
                        ),
                      ),
                      TextButton(
                        onPressed: () {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(
                                content:
                                    Text('Vehicle registration akan ditambah.')),
                          );
                        },
                        style: TextButton.styleFrom(
                          foregroundColor: ScpsColors.burntRose,
                        ),
                        child: const Text('Register',
                            style: TextStyle(fontWeight: FontWeight.bold)),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 16),
              ],

              // WELCOME BANNER
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(20),
                decoration: BoxDecoration(
                  gradient: const LinearGradient(
                    colors: [ScpsColors.nightBordeaux, ScpsColors.burntRose],
                    begin: Alignment.topLeft,
                    end: Alignment.bottomRight,
                  ),
                  borderRadius: BorderRadius.circular(20),
                  boxShadow: [
                    BoxShadow(
                      color: ScpsColors.nightBordeaux.withValues(alpha: 0.25),
                      blurRadius: 12,
                      offset: const Offset(0, 6),
                    ),
                  ],
                ),
                child: Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Welcome back, $firstName!',
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 21,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          const SizedBox(height: 6),
                          const Text(
                            'Find available parking spaces around your campus.',
                            style: TextStyle(
                                color: ScpsColors.peachFuzz, fontSize: 13),
                          ),
                          const SizedBox(height: 10),
                          Text(
                            faculty.toUpperCase(),
                            style: const TextStyle(
                              color: Colors.white70,
                              fontSize: 11,
                              fontWeight: FontWeight.w600,
                              letterSpacing: 0.8,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 10),
                    const Text('🚗', style: TextStyle(fontSize: 42)),
                  ],
                ),
              ),

              const SizedBox(height: 16),

              // PARKING STATUS BANNER
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(16),
                  border: Border(
                    left: BorderSide(
                      color: hasUnpaidViolation
                          ? ScpsColors.dustyMauve
                          : ScpsColors.burntRose,
                      width: 5,
                    ),
                  ),
                  boxShadow: [
                    BoxShadow(
                      color: ScpsColors.nightBordeaux.withValues(alpha: 0.06),
                      blurRadius: 10,
                      offset: const Offset(0, 4),
                    ),
                  ],
                ),
                child: Row(
                  children: [
                    Text(
                      hasUnpaidViolation ? '⚠️' : '✅',
                      style: const TextStyle(fontSize: 28),
                    ),
                    const SizedBox(width: 14),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            hasUnpaidViolation
                                ? 'Parking Violation Detected'
                                : "You're parking safely!",
                            style: const TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.bold,
                              color: ScpsColors.nightBordeaux,
                            ),
                          ),
                          const SizedBox(height: 3),
                          Text(
                            hasUnpaidViolation
                                ? 'Please settle your fine to avoid clamping.'
                                : 'No parking violations detected. Have a great day!',
                            style: const TextStyle(
                                fontSize: 12, color: Colors.black54),
                          ),
                        ],
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 22),

              // PARKING ZONES
              Text(
                role.toLowerCase() == 'staff'
                    ? 'Staff Parking Zone'
                    : 'Student Parking Zone',
                style: const TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.bold,
                  color: ScpsColors.nightBordeaux,
                ),
              ),
              const SizedBox(height: 12),

              if (role.toLowerCase() == 'student')
              _ZoneCard(
                emoji: '🎓',
                badgeText: 'Student',
                badgeBg: ScpsColors.peachFuzz,
                badgeTextColor: ScpsColors.nightBordeaux,
                title: 'Student Parking',
                total: studentTotal,
                available: studentAvailable,
                occupied: studentOccupied,
                progressColor: ScpsColors.burntRose,
                onTapMap: _openCampusMap,
              )
              else if (role.toLowerCase() == 'staff')
                _ZoneCard(
                  emoji: '🏢',
                  badgeText: 'Staff Only',
                  badgeBg: ScpsColors.powderBlush,
                  badgeTextColor: ScpsColors.nightBordeaux,
                  title: 'Staff Parking',
                  total: staffTotal,
                  available: staffAvailable,
                  occupied: staffOccupied,
                  progressColor: ScpsColors.dustyMauve,
                  onTapMap: _openCampusMap,
                ),

              const SizedBox(height: 24),

              const Center(
                child: Text(
                  'Smart Campus Parking System © 2026',
                  style: TextStyle(fontSize: 11, color: Colors.black45),
                ),
              ),
              const SizedBox(height: 8),
            ],
          ),
        ),
      ),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: _selectedIndex,
        onTap: _onNavTap,
        type: BottomNavigationBarType.fixed,
        backgroundColor: Colors.white,
        selectedItemColor: ScpsColors.burntRose,
        unselectedItemColor: Colors.black45,
        selectedLabelStyle:
            const TextStyle(fontWeight: FontWeight.bold, fontSize: 12),
        items: const [
          BottomNavigationBarItem(
              icon: Icon(Icons.home_rounded), label: 'Dashboard'),
          BottomNavigationBarItem(
              icon: Icon(Icons.credit_card_rounded), label: 'Payment'),
          BottomNavigationBarItem(
              icon: Icon(Icons.notifications_rounded), label: 'Notifications'),
          BottomNavigationBarItem(
              icon: Icon(Icons.person_rounded), label: 'My Profile'),
        ],
      ),
    );
  }
}

class _ZoneCard extends StatelessWidget {
  final String emoji;
  final String badgeText;
  final Color badgeBg;
  final Color badgeTextColor;
  final String title;
  final int total;
  final int available;
  final int occupied;
  final Color progressColor;
  final VoidCallback onTapMap;

  const _ZoneCard({
    required this.emoji,
    required this.badgeText,
    required this.badgeBg,
    required this.badgeTextColor,
    required this.title,
    required this.total,
    required this.available,
    required this.occupied,
    required this.progressColor,
    required this.onTapMap,
  });

  @override
  Widget build(BuildContext context) {
    final double ratio = total > 0 ? available / total : 0.0;

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(18),
        boxShadow: [
          BoxShadow(
            color: ScpsColors.nightBordeaux.withValues(alpha: 0.06),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(emoji, style: const TextStyle(fontSize: 24)),
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: badgeBg,
                  borderRadius: BorderRadius.circular(999),
                ),
                child: Text(
                  badgeText,
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.bold,
                    color: badgeTextColor,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(
            title,
            style: const TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
              color: ScpsColors.nightBordeaux,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'Total spaces: $total',
            style: const TextStyle(fontSize: 13, color: Colors.black87),
          ),
          Text(
            available == 0
                ? 'Available spaces: 0 (FULL)'
                : 'Available spaces: $available',
            style: TextStyle(
              fontSize: 13,
              fontWeight: available == 0 ? FontWeight.bold : FontWeight.normal,
              color: available == 0 ? ScpsColors.dustyMauve : Colors.black87,
            ),
          ),
          Text(
            'Occupied spaces: $occupied',
            style: const TextStyle(fontSize: 13, color: Colors.black87),
          ),
          const SizedBox(height: 12),
          ClipRRect(
            borderRadius: BorderRadius.circular(999),
            child: LinearProgressIndicator(
              value: ratio,
              minHeight: 8,
              backgroundColor: ScpsColors.peachFuzz.withValues(alpha: 0.5),
              valueColor: AlwaysStoppedAnimation<Color>(progressColor),
            ),
          ),
          const SizedBox(height: 12),
          Align(
            alignment: Alignment.centerRight,
            child: TextButton(
              onPressed: onTapMap,
              style: TextButton.styleFrom(
                foregroundColor: ScpsColors.burntRose,
                padding: EdgeInsets.zero,
              ),
              child: const Text(
                'View Parking Map →',
                style: TextStyle(fontWeight: FontWeight.bold),
              ),
            ),
          ),
        ],
      ),
    );
  }
}