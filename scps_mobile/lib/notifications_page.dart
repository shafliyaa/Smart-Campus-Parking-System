import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dashboard_page.dart';

class NotificationsPage extends StatefulWidget {
  final Map<String, dynamic> user;

  const NotificationsPage({super.key, required this.user});

  @override
  State<NotificationsPage> createState() => _NotificationsPageState();
}

class _NotificationsPageState extends State<NotificationsPage> {
  final String _baseUrl = 'https://quest-pike-shopper-knowledge.trycloudflare.com';

  bool _isLoading = true;
  String _activeFilter = 'all'; // all, violation, payment, resolved
  List _notifications = [];

  @override
  void initState() {
    super.initState();
    _fetchNotifications();
  }

  Future<void> _fetchNotifications() async {
    setState(() => _isLoading = true);

    final userId = widget.user['user_id']?.toString() ?? '';
    final plate = Uri.encodeComponent((widget.user['plate'] ?? '').toString());

    final url = userId.isNotEmpty
        ? '$_baseUrl/api/notifications?user_id=$userId'
        : '$_baseUrl/api/notifications?plate=$plate';

    try {
      final res = await http.get(Uri.parse(url));
      if (res.statusCode == 200) {
        final data = jsonDecode(res.body);
        if (mounted) {
          setState(() {
            _notifications = data['notifications'] ?? [];
          });
        }
      }
    } catch (_) {
      // Kekalkan senarai kosong jika backend belum dapat dicapai
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  List _getFilteredNotifications() {
    if (_activeFilter == 'all') return _notifications;

    return _notifications.where((item) {
      final type = (item['type'] ?? '').toString().toLowerCase();
      if (_activeFilter == 'violation') {
        return type == 'alert' || type == 'warning';
      } else if (_activeFilter == 'payment') {
        return type == 'success' || type == 'payment';
      } else if (_activeFilter == 'resolved') {
        return type == 'success' || type == 'resolved';
      }
      return true;
    }).toList();
  }

  String _formatDate(dynamic raw) {
    if (raw == null) return '-';
    try {
      final dt = DateTime.parse(raw.toString());
      final day = dt.day.toString().padLeft(2, '0');
      final month = dt.month.toString().padLeft(2, '0');
      final hour = dt.hour.toString().padLeft(2, '0');
      final min = dt.minute.toString().padLeft(2, '0');
      return '$day/$month/${dt.year}, $hour:$min';
    } catch (_) {
      return raw.toString();
    }
  }

  @override
  Widget build(BuildContext context) {
    final fullName = (widget.user['name'] ?? 'User').toString();
    final role = (widget.user['role'] ?? 'Student').toString();
    final avatarLetter = fullName.isNotEmpty ? fullName[0].toUpperCase() : 'U';
    final filteredList = _getFilteredNotifications();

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
              'Notifications',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
            Text(
              'Parking violation alerts and reminders',
              style: TextStyle(fontSize: 11, color: ScpsColors.peachFuzz),
            ),
          ],
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: CircleAvatar(
              radius: 16,
              backgroundColor: ScpsColors.powderBlush,
              child: Text(
                avatarLetter,
                style: const TextStyle(
                  color: ScpsColors.nightBordeaux,
                  fontWeight: FontWeight.bold,
                  fontSize: 13,
                ),
              ),
            ),
          ),
        ],
      ),
      body: RefreshIndicator(
        color: ScpsColors.burntRose,
        onRefresh: _fetchNotifications,
        child: SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // User mini label
              Row(
                children: [
                  Text(
                    fullName,
                    style: const TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.bold,
                      color: ScpsColors.nightBordeaux,
                    ),
                  ),
                  const SizedBox(width: 8),
                  Container(
                    padding:
                        const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                    decoration: BoxDecoration(
                      color: ScpsColors.peachFuzz,
                      borderRadius: BorderRadius.circular(999),
                    ),
                    child: Text(
                      role,
                      style: const TextStyle(
                        fontSize: 10,
                        fontWeight: FontWeight.bold,
                        color: ScpsColors.nightBordeaux,
                      ),
                    ),
                  ),
                ],
              ),

              const SizedBox(height: 14),

              // PAGE INTRODUCTION BANNER (ikut versi web)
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
                      color: ScpsColors.nightBordeaux.withValues(alpha: 0.22),
                      blurRadius: 12,
                      offset: const Offset(0, 6),
                    ),
                  ],
                ),
                child: const Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Parking Notifications 🔔',
                            style: TextStyle(
                              color: Colors.white,
                              fontSize: 20,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          SizedBox(height: 6),
                          Text(
                            'Stay informed about unauthorised parking in Staff Parking areas.',
                            style: TextStyle(
                              color: ScpsColors.peachFuzz,
                              fontSize: 12.5,
                            ),
                          ),
                        ],
                      ),
                    ),
                    SizedBox(width: 10),
                    Text('🔔', style: TextStyle(fontSize: 38)),
                  ],
                ),
              ),

              const SizedBox(height: 22),

              // NOTIFICATION HISTORY SECTION
              const Text(
                'Notification History',
                style: TextStyle(
                  fontSize: 17,
                  fontWeight: FontWeight.bold,
                  color: ScpsColors.nightBordeaux,
                ),
              ),
              const SizedBox(height: 4),
              const Text(
                'View your parking alerts, reminders and payment notifications.',
                style: TextStyle(fontSize: 12.5, color: Colors.black54),
              ),

              const SizedBox(height: 14),

              // NOTIFICATION FILTERS (All, Violations, Payments, Resolved)
              SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: Row(
                  children: [
                    _buildFilterChip('All', 'all'),
                    const SizedBox(width: 8),
                    _buildFilterChip('Violations', 'violation'),
                    const SizedBox(width: 8),
                    _buildFilterChip('Payments', 'payment'),
                    const SizedBox(width: 8),
                    _buildFilterChip('Resolved', 'resolved'),
                  ],
                ),
              ),

              const SizedBox(height: 16),

              // DYNAMIC NOTIFICATION LIST
              if (_isLoading)
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 40),
                  child: Center(
                    child:
                        CircularProgressIndicator(color: ScpsColors.burntRose),
                  ),
                )
              else if (filteredList.isEmpty)
                _buildEmptyState()
              else
                Column(
                  children: filteredList
                      .map((item) => _buildNotificationCard(item))
                      .toList(),
                ),

              const SizedBox(height: 24),

              // FOOTER
              const Center(
                child: Text(
                  'Smart Campus Parking System (SCPS) © 2026',
                  style: TextStyle(fontSize: 11, color: Colors.black45),
                ),
              ),
              const SizedBox(height: 8),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildFilterChip(String label, String value) {
    final isActive = _activeFilter == value;

    return ChoiceChip(
      label: Text(label),
      selected: isActive,
      onSelected: (_) {
        setState(() => _activeFilter = value);
      },
      selectedColor: ScpsColors.burntRose,
      backgroundColor: Colors.white,
      labelStyle: TextStyle(
        color: isActive ? Colors.white : ScpsColors.nightBordeaux,
        fontWeight: FontWeight.bold,
        fontSize: 12.5,
      ),
      side: BorderSide(
        color: isActive ? ScpsColors.burntRose : Colors.black12,
      ),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(999),
      ),
      showCheckmark: false,
    );
  }

  Widget _buildEmptyState() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(28),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            color: ScpsColors.nightBordeaux.withValues(alpha: 0.05),
            blurRadius: 10,
            offset: const Offset(0, 4),
          ),
        ],
      ),
      child: Column(
        children: [
          Icon(
            Icons.notifications_none_rounded,
            size: 52,
            color: ScpsColors.burntRose.withValues(alpha: 0.45),
          ),
          const SizedBox(height: 12),
          const Text(
            'No Notifications Found',
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.bold,
              color: ScpsColors.nightBordeaux,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            _activeFilter == 'all'
                ? 'You are all caught up! Alerts about parking violations and payments will appear here.'
                : 'No $_activeFilter notifications available right now.',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 12.5, color: Colors.black54),
          ),
        ],
      ),
    );
  }

  Widget _buildNotificationCard(dynamic item) {
    final type = (item['type'] ?? 'info').toString();
    final isUnread = item['is_unread'] == true;

    Color accentColor = ScpsColors.burntRose;
    IconData iconData = Icons.notifications_rounded;
    String badgeText = 'INFO';

    if (type == 'alert') {
      accentColor = ScpsColors.dustyMauve;
      iconData = Icons.lock_rounded;
      badgeText = 'CLAMPED';
    } else if (type == 'warning') {
      accentColor = Colors.orange.shade700;
      iconData = Icons.warning_amber_rounded;
      badgeText = 'VIOLATION';
    } else if (type == 'success') {
      accentColor = Colors.green.shade600;
      iconData = Icons.check_circle_rounded;
      badgeText = 'RESOLVED';
    }

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border(
          left: BorderSide(color: accentColor, width: 4),
        ),
        boxShadow: [
          BoxShadow(
            color: ScpsColors.nightBordeaux.withValues(alpha: 0.05),
            blurRadius: 8,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            padding: const EdgeInsets.all(10),
            decoration: BoxDecoration(
              color: accentColor.withValues(alpha: 0.12),
              shape: BoxShape.circle,
            ),
            child: Icon(iconData, color: accentColor, size: 22),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        (item['title'] ?? 'Notification').toString(),
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight:
                              isUnread ? FontWeight.bold : FontWeight.w600,
                          color: ScpsColors.nightBordeaux,
                        ),
                      ),
                    ),
                    Container(
                      padding: const EdgeInsets.symmetric(
                          horizontal: 8, vertical: 3),
                      decoration: BoxDecoration(
                        color: accentColor.withValues(alpha: 0.12),
                        borderRadius: BorderRadius.circular(999),
                      ),
                      child: Text(
                        badgeText,
                        style: TextStyle(
                          fontSize: 9.5,
                          fontWeight: FontWeight.bold,
                          color: accentColor,
                        ),
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 5),
                Text(
                  (item['message'] ?? '').toString(),
                  style: const TextStyle(fontSize: 12.5, color: Colors.black87),
                ),
                const SizedBox(height: 6),
                Text(
                  _formatDate(item['time']),
                  style: const TextStyle(fontSize: 11, color: Colors.black45),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}