import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'vehicle_registration_page.dart';

class ProfilePage extends StatefulWidget {
  final Map<String, dynamic> user;

  const ProfilePage({super.key, required this.user});

  @override
  State<ProfilePage> createState() => _ProfilePageState();
}

class _ProfilePageState extends State<ProfilePage> {
  static const nightBordeaux = Color(0xFF461220);
  static const burntRose = Color(0xFF8C2F39);
  static const dustyMauve = Color(0xFFB23A48);
  static const peachFuzz = Color(0xFFFED0BB);
  static const bgSoft = Color(0xFFFFF8F6);

  // Ganti URL ni kalau guna Cloudflare Tunnel untuk test di phone
  final String _baseUrl = 'https://quest-pike-shopper-knowledge.trycloudflare.com';

  var _vehicles = [];
  bool _isLoadingVehicles = true;

  @override
  void initState() {
    super.initState();
    _fetchVehicles();
  }

  Future<void> _fetchVehicles() async {
    final userId = widget.user['user_id'];
    if (userId == null) {
      setState(() => _isLoadingVehicles = false);
      return;
    }

    setState(() => _isLoadingVehicles = true);

    try {
      final res = await http.get(
        Uri.parse('$_baseUrl/api/my-vehicles?user_id=$userId'),
      );

      if (res.statusCode == 200) {
        final data = jsonDecode(res.body);
        final list = (data['vehicles'] as List? ?? [])
            .map((e) => Map<String, dynamic>.from(e))
            .toList();

        if (mounted) {
          setState(() {
            _vehicles = list;
            _isLoadingVehicles = false;
          });
        }
      } else {
        if (mounted) setState(() => _isLoadingVehicles = false);
      }
    } catch (_) {
      if (mounted) setState(() => _isLoadingVehicles = false);
    }
  }

  Future<void> _openVehicleForm({Map<String, dynamic>? existingVehicle}) async {
    final changed = await Navigator.push(
      context,
      MaterialPageRoute(
        builder: (_) => VehicleRegistrationPage(
          userId: widget.user['user_id'],
          existingVehicle: existingVehicle,
        ),
      ),
    );

    if (changed == true) {
      _fetchVehicles();
    }
  }

  @override
  Widget build(BuildContext context) {
    final name = widget.user['name']?.toString() ?? '-';
    final email = widget.user['email']?.toString() ?? '-';
    final role = widget.user['role']?.toString() ?? 'Student';
    final matric = widget.user['matricNumber']?.toString() ?? '-';
    final faculty = widget.user['faculty']?.toString() ?? '-';
    final isStudent = role.toLowerCase() == 'student';

    return Scaffold(
      backgroundColor: bgSoft,
      appBar: AppBar(
        backgroundColor: nightBordeaux,
        foregroundColor: Colors.white,
        elevation: 0,
        title: const Text(
          'My Profile',
          style: TextStyle(fontWeight: FontWeight.bold),
        ),
      ),
      body: SafeArea(
        child: RefreshIndicator(
          color: burntRose,
          onRefresh: _fetchVehicles,
          child: SingleChildScrollView(
            physics: const AlwaysScrollableScrollPhysics(),
            padding: const EdgeInsets.all(16),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                // WELCOME HEADER BANNER
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(20),
                  decoration: BoxDecoration(
                    gradient: const LinearGradient(
                      colors: [nightBordeaux, burntRose],
                      begin: Alignment.topLeft,
                      end: Alignment.bottomRight,
                    ),
                    borderRadius: BorderRadius.circular(20),
                    boxShadow: [
                      BoxShadow(
                        color: nightBordeaux.withValues(alpha: 0.2),
                        blurRadius: 10,
                        offset: const Offset(0, 5),
                      ),
                    ],
                  ),
                  child: const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        'My Profile',
                        style: TextStyle(
                          color: Colors.white,
                          fontSize: 22,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      SizedBox(height: 6),
                      Text(
                        'View your personal and vehicle information.',
                        style: TextStyle(color: peachFuzz, fontSize: 13),
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 20),

                // PERSONAL INFORMATION
                const _SectionTitle('Personal Information'),
                _ProfileCard(
                  children: [
                    _ProfileRow(
                      icon: Icons.person_outline_rounded,
                      label: 'Full Name',
                      value: name,
                    ),
                    const Divider(height: 22),
                    _ProfileRow(
                      icon: Icons.email_outlined,
                      label: 'Email',
                      value: email,
                    ),
                    const Divider(height: 22),
                    _ProfileRow(
                      icon: Icons.verified_user_outlined,
                      label: 'User Role',
                      value: role,
                    ),
                  ],
                ),

                const SizedBox(height: 20),

                // STUDENT / STAFF INFORMATION
                _SectionTitle(
                  isStudent ? 'Student Information' : 'Staff Information',
                ),
                _ProfileCard(
                  children: [
                    if (isStudent) ...[
                      _ProfileRow(
                        icon: Icons.badge_outlined,
                        label: 'Matriculation Number',
                        value: matric,
                      ),
                      const Divider(height: 22),
                    ],
                    _ProfileRow(
                      icon: Icons.school_outlined,
                      label: 'School / Faculty',
                      value: faculty,
                    ),
                  ],
                ),

                const SizedBox(height: 20),

                // VEHICLE INFORMATION
                const _SectionTitle('Vehicle Information'),
                _ProfileCard(
                  children: [
                    if (_isLoadingVehicles)
                      const Padding(
                        padding: EdgeInsets.symmetric(vertical: 16),
                        child: Center(
                          child: CircularProgressIndicator(color: burntRose),
                        ),
                      )
                    else if (_vehicles.isEmpty)
                      const Row(
                        children: [
                          Icon(
                            Icons.directions_car_outlined,
                            color: dustyMauve,
                            size: 22,
                          ),
                          SizedBox(width: 12),
                          Expanded(
                            child: Text(
                              'No registered vehicle found yet.',
                              style: TextStyle(
                                fontSize: 14,
                                color: Colors.black54,
                              ),
                            ),
                          ),
                        ],
                      )
                    else
                      Column(
                        children: _vehicles.map((v) {
                          final type = (v['vehicle_type'] ?? '').toString();
                          final isMotor = type.toLowerCase() == 'motorcycle';
                          final brand = (v['vehicle_brand'] ?? '-').toString();
                          final model = (v['vehicle_model'] ?? '-').toString();
                          final color = (v['vehicle_color'] ?? '-').toString();

                          return Container(
                            width: double.infinity,
                            margin: const EdgeInsets.only(bottom: 12),
                            padding: const EdgeInsets.all(14),
                            decoration: BoxDecoration(
                              color: bgSoft,
                              borderRadius: BorderRadius.circular(14),
                              border: Border.all(color: peachFuzz),
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Row(
                                  mainAxisAlignment:
                                      MainAxisAlignment.spaceBetween,
                                  children: [
                                    Row(
                                      children: [
                                        Text(
                                          isMotor ? '🏍️' : '🚗',
                                          style: const TextStyle(fontSize: 20),
                                        ),
                                        const SizedBox(width: 8),
                                        Text(
                                          (v['plate_number'] ?? '-').toString(),
                                          style: const TextStyle(
                                            fontSize: 16,
                                            fontWeight: FontWeight.bold,
                                            color: nightBordeaux,
                                          ),
                                        ),
                                      ],
                                    ),
                                    TextButton.icon(
                                      onPressed: () => _openVehicleForm(
                                        existingVehicle: v,
                                      ),
                                      icon: const Icon(
                                        Icons.edit_outlined,
                                        size: 16,
                                      ),
                                      label: const Text('Update'),
                                      style: TextButton.styleFrom(
                                        foregroundColor: burntRose,
                                        padding: const EdgeInsets.symmetric(
                                          horizontal: 8,
                                        ),
                                      ),
                                    ),
                                  ],
                                ),
                                const Divider(height: 16),
                                _DetailLine('Vehicle Type', type.isEmpty ? '-' : type),
                                _DetailLine('Brand', brand.isEmpty ? '-' : brand),
                                _DetailLine('Model', model.isEmpty ? '-' : model),
                                _DetailLine('Colour', color.isEmpty ? '-' : color),
                              ],
                            ),
                          );
                        }).toList(),
                      ),

                    const SizedBox(height: 8),
                    SizedBox(
                      width: double.infinity,
                      child: ElevatedButton.icon(
                        onPressed: () => _openVehicleForm(),
                        icon: const Icon(Icons.add_rounded),
                        label: const Text(
                          'Register New Vehicle',
                          style: TextStyle(fontWeight: FontWeight.bold),
                        ),
                        style: ElevatedButton.styleFrom(
                          backgroundColor: burntRose,
                          foregroundColor: Colors.white,
                          padding: const EdgeInsets.symmetric(vertical: 13),
                          shape: RoundedRectangleBorder(
                            borderRadius: BorderRadius.circular(12),
                          ),
                        ),
                      ),
                    ),
                  ],
                ),

                const SizedBox(height: 24),
                const Center(
                  child: Text(
                    'Smart Campus Parking System (SCPS)',
                    style: TextStyle(fontSize: 11, color: Colors.black45),
                  ),
                ),
                const SizedBox(height: 10),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _DetailLine extends StatelessWidget {
  final String label;
  final String value;

  const _DetailLine(this.label, this.value);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 3),
      child: Row(
        children: [
          SizedBox(
            width: 105,
            child: Text(
              '$label:',
              style: const TextStyle(fontSize: 13, color: Colors.black54),
            ),
          ),
          Expanded(
            child: Text(
              value,
              style: const TextStyle(
                fontSize: 13,
                fontWeight: FontWeight.w600,
                color: _ProfilePageState.nightBordeaux,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _SectionTitle extends StatelessWidget {
  final String text;
  const _SectionTitle(this.text);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 10),
      child: Text(
        text,
        style: const TextStyle(
          fontSize: 16,
          fontWeight: FontWeight.bold,
          color: _ProfilePageState.nightBordeaux,
        ),
      ),
    );
  }
}

class _ProfileCard extends StatelessWidget {
  final List<Widget> children;
  const _ProfileCard({required this.children});

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: _ProfilePageState.peachFuzz),
        boxShadow: [
          BoxShadow(
            color: _ProfilePageState.nightBordeaux.withValues(alpha: 0.05),
            blurRadius: 8,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: children,
      ),
    );
  }
}

class _ProfileRow extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;

  const _ProfileRow({
    required this.icon,
    required this.label,
    required this.value,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(icon, color: _ProfilePageState.burntRose, size: 22),
        const SizedBox(width: 14),
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                style: const TextStyle(fontSize: 12, color: Colors.black54),
              ),
              const SizedBox(height: 2),
              Text(
                value,
                style: const TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.w600,
                  color: _ProfilePageState.nightBordeaux,
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}