import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'dashboard_page.dart';

class PaymentPage extends StatefulWidget {
  final Map<String, dynamic> user;

  const PaymentPage({super.key, required this.user});

  @override
  State<PaymentPage> createState() => _PaymentPageState();
}

class _PaymentPageState extends State<PaymentPage>
    with SingleTickerProviderStateMixin {
  final String _baseUrl = 'https://quest-pike-shopper-knowledge.trycloudflare.com';

  late TabController _tabController;

  bool _isLoading = true;
  bool _isPaying = false;
  String _selectedMethod = 'Online Banking (FPX)';

  List _violations = [];
  List _history = [];
  double _totalAmount = 0.0;

  @override
  void initState() {
    super.initState();
    _tabController = TabController(length: 2, vsync: this);
    _fetchAllData();
  }

  @override
  void dispose() {
    _tabController.dispose();
    super.dispose();
  }

  Future<void> _fetchAllData() async {
    setState(() => _isLoading = true);
    final rawPlate = (widget.user['plate'] ?? '').toString().trim();

    if (rawPlate.isEmpty) {
      setState(() {
        _violations = [];
        _history = [];
        _totalAmount = 0.0;
        _isLoading = false;
      });
      return;
    }

    final plate = Uri.encodeComponent(rawPlate);

    try {
      // 1. Ambil saman belum bayar
      final resUnpaid = await http.get(
        Uri.parse('$_baseUrl/api/violations?plate=$plate'),
      );
      if (resUnpaid.statusCode == 200) {
        final data = jsonDecode(resUnpaid.body);
        final List<dynamic> list = data['violations'] ?? [];
        final parsed = list.map((e) => Map<String, dynamic>.from(e)).toList();

        double sum = 0.0;
        for (final v in parsed) {
          sum += double.tryParse(v['fine_amount'].toString()) ?? 0.0;
        }
        _violations = parsed;
        _totalAmount = sum;
      }

      // 2. Ambil sejarah bayaran (History)
      final resHistory = await http.get(
        Uri.parse('$_baseUrl/api/payment-history?plate=$plate'),
      );
      if (resHistory.statusCode == 200) {
        final hData = jsonDecode(resHistory.body);
        final List<dynamic> hList = hData['history'] ?? [];
        _history = hList.map((e) => Map<String, dynamic>.from(e)).toList();
      }
    } catch (_) {
      // Kekalkan data sedia ada jika backend belum dapat dicapai
    } finally {
      if (mounted) setState(() => _isLoading = false);
    }
  }

  Future<void> _handlePayment() async {
    if (_violations.isEmpty) return;

    setState(() => _isPaying = true);

    try {
      final violationIds = _violations.map((v) => v['violation_id']).toList();
      final res = await http.post(
        Uri.parse('$_baseUrl/api/pay'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'violation_ids': violationIds,
          'payment_method': _selectedMethod,
        }),
      );

      if (!mounted) return;

      if (res.statusCode == 200) {
        _showSuccessDialog();
      } else {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Payment failed. Please try again.'),
            backgroundColor: ScpsColors.dustyMauve,
          ),
        );
      }
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Unable to connect to payment server.'),
          backgroundColor: ScpsColors.dustyMauve,
        ),
      );
    } finally {
      if (mounted) setState(() => _isPaying = false);
    }
  }

  void _showSuccessDialog() {
    showDialog(
      context: context,
      barrierDismissible: false,
      builder: (_) => AlertDialog(
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(20)),
        title: const Column(
          children: [
            Icon(Icons.check_circle_rounded, color: Colors.green, size: 54),
            SizedBox(height: 10),
            Text(
              'Payment Successful!',
              style: TextStyle(
                color: ScpsColors.nightBordeaux,
                fontWeight: FontWeight.bold,
              ),
            ),
          ],
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(
              'RM ${_totalAmount.toStringAsFixed(2)}',
              style: const TextStyle(
                fontSize: 26,
                fontWeight: FontWeight.bold,
                color: ScpsColors.burntRose,
              ),
            ),
            const SizedBox(height: 6),
            Text(
              'Paid via $_selectedMethod',
              style: const TextStyle(fontSize: 13, color: Colors.black54),
            ),
            const SizedBox(height: 12),
            const Text(
              'Your parking fine has been cleared and moved to Payment History.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 12, color: Colors.black87),
            ),
          ],
        ),
        actions: [
          SizedBox(
            width: double.infinity,
            child: ElevatedButton(
              style: ElevatedButton.styleFrom(
                backgroundColor: ScpsColors.burntRose,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              onPressed: () {
                Navigator.pop(context); // tutup dialog
                _fetchAllData(); // refresh kedua-dua tab
                _tabController.animateTo(1); // terus buka tab History
              },
              child: const Text('View Receipt in History'),
            ),
          ),
        ],
      ),
    );
  }

  String _formatDate(dynamic raw) {
    if (raw == null) return '-';
    final str = raw.toString();
    try {
      final dt = DateTime.parse(str);
      final day = dt.day.toString().padLeft(2, '0');
      final month = dt.month.toString().padLeft(2, '0');
      final hour = dt.hour.toString().padLeft(2, '0');
      final min = dt.minute.toString().padLeft(2, '0');
      return '$day/$month/${dt.year}, $hour:$min';
    } catch (_) {
      return str;
    }
  }

  @override
  Widget build(BuildContext context) {
    final plate = (widget.user['plate'] ?? 'Not Registered').toString();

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
              'Fine Payment',
              style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
            ),
            Text(
              'Settle fines & view payment history',
              style: TextStyle(fontSize: 11, color: ScpsColors.peachFuzz),
            ),
          ],
        ),
        bottom: TabBar(
          controller: _tabController,
          indicatorColor: ScpsColors.peachFuzz,
          indicatorWeight: 3,
          labelColor: Colors.white,
          unselectedLabelColor: Colors.white60,
          labelStyle: const TextStyle(fontWeight: FontWeight.bold, fontSize: 13),
          tabs: [
            Tab(text: 'Unpaid (${_violations.length})'),
            Tab(text: 'History (${_history.length})'),
          ],
        ),
      ),
      body: _isLoading
          ? const Center(
              child: CircularProgressIndicator(color: ScpsColors.burntRose),
            )
          : TabBarView(
              controller: _tabController,
              children: [
                // TAB 1: UNPAID
                RefreshIndicator(
                  color: ScpsColors.burntRose,
                  onRefresh: _fetchAllData,
                  child: SingleChildScrollView(
                    physics: const AlwaysScrollableScrollPhysics(),
                    padding: const EdgeInsets.all(16),
                    child: _violations.isEmpty
                        ? _buildNoFineState(plate)
                        : _buildPaymentContent(),
                  ),
                ),

                // TAB 2: HISTORY
                RefreshIndicator(
                  color: ScpsColors.burntRose,
                  onRefresh: _fetchAllData,
                  child: SingleChildScrollView(
                    physics: const AlwaysScrollableScrollPhysics(),
                    padding: const EdgeInsets.all(16),
                    child: _history.isEmpty
                        ? _buildNoHistoryState(plate)
                        : Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: _history
                                .map((h) => _buildHistoryCard(h))
                                .toList(),
                          ),
                  ),
                ),
              ],
            ),
    );
  }

  Widget _buildNoFineState(String plate) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(top: 24),
      padding: const EdgeInsets.all(28),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            color: ScpsColors.nightBordeaux.withValues(alpha: 0.06),
            blurRadius: 12,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: Column(
        children: [
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              color: Colors.green.withValues(alpha: 0.12),
              shape: BoxShape.circle,
            ),
            child: const Icon(
              Icons.verified_rounded,
              color: Colors.green,
              size: 54,
            ),
          ),
          const SizedBox(height: 16),
          const Text(
            'All Clear!',
            style: TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.bold,
              color: ScpsColors.nightBordeaux,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            'No outstanding parking fines for vehicle $plate.',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 13, color: Colors.black54),
          ),
          const SizedBox(height: 24),
          SizedBox(
            width: double.infinity,
            child: OutlinedButton.icon(
              icon: const Icon(Icons.history_rounded),
              label: const Text('View Payment History'),
              style: OutlinedButton.styleFrom(
                foregroundColor: ScpsColors.burntRose,
                side: const BorderSide(color: ScpsColors.burntRose),
                padding: const EdgeInsets.symmetric(vertical: 14),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(12),
                ),
              ),
              onPressed: () => _tabController.animateTo(1),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildNoHistoryState(String plate) {
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(top: 24),
      padding: const EdgeInsets.all(28),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(20),
        boxShadow: [
          BoxShadow(
            color: ScpsColors.nightBordeaux.withValues(alpha: 0.06),
            blurRadius: 12,
            offset: const Offset(0, 6),
          ),
        ],
      ),
      child: Column(
        children: [
          Icon(
            Icons.receipt_long_rounded,
            color: ScpsColors.burntRose.withValues(alpha: 0.4),
            size: 54,
          ),
          const SizedBox(height: 14),
          const Text(
            'No Payment History',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.bold,
              color: ScpsColors.nightBordeaux,
            ),
          ),
          const SizedBox(height: 6),
          Text(
            'Completed fine payments for $plate will appear here.',
            textAlign: TextAlign.center,
            style: const TextStyle(fontSize: 13, color: Colors.black54),
          ),
        ],
      ),
    );
  }

  Widget _buildHistoryCard(Map<String, dynamic> h) {
    final amount = double.tryParse(h['fine_amount'].toString()) ?? 0.0;
    final paidAt = _formatDate(h['released_at'] ?? h['violation_time']);

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border(
          left: BorderSide(color: Colors.green.shade600, width: 4),
        ),
        boxShadow: [
          BoxShadow(
            color: ScpsColors.nightBordeaux.withValues(alpha: 0.05),
            blurRadius: 8,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                (h['plate_number'] ?? '-').toString(),
                style: const TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: ScpsColors.nightBordeaux,
                ),
              ),
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: Colors.green.withValues(alpha: 0.14),
                  borderRadius: BorderRadius.circular(999),
                ),
                child: const Text(
                  'PAID',
                  style: TextStyle(
                    fontSize: 10,
                    fontWeight: FontWeight.bold,
                    color: Colors.green,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            (h['violation_type'] ?? 'Unauthorized parking').toString(),
            style: const TextStyle(fontSize: 13, color: Colors.black87),
          ),
          const SizedBox(height: 6),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Paid on: $paidAt',
                style: const TextStyle(fontSize: 11, color: Colors.black54),
              ),
              Text(
                'RM ${amount.toStringAsFixed(2)}',
                style: TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                  color: Colors.green.shade700,
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            'Zone: ${(h['parking_zone'] ?? '-').toString()} • Ref #${h['violation_id']}',
            style: const TextStyle(fontSize: 11, color: Colors.black45),
          ),
        ],
      ),
    );
  }

  Widget _buildPaymentContent() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // TOTAL AMOUNT BANNER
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
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'TOTAL OUTSTANDING',
                style: TextStyle(
                  color: ScpsColors.peachFuzz,
                  fontSize: 11,
                  fontWeight: FontWeight.bold,
                  letterSpacing: 1.1,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                'RM ${_totalAmount.toStringAsFixed(2)}',
                style: const TextStyle(
                  color: Colors.white,
                  fontSize: 32,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                '${_violations.length} unpaid violation(s)',
                style: const TextStyle(color: Colors.white70, fontSize: 12),
              ),
            ],
          ),
        ),

        const SizedBox(height: 22),

        const Text(
          'Violation Details',
          style: TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.bold,
            color: ScpsColors.nightBordeaux,
          ),
        ),
        const SizedBox(height: 10),

        ..._violations.map((v) => _buildViolationCard(v)),

        const SizedBox(height: 16),

        const Text(
          'Select Payment Method',
          style: TextStyle(
            fontSize: 16,
            fontWeight: FontWeight.bold,
            color: ScpsColors.nightBordeaux,
          ),
        ),
        const SizedBox(height: 10),

        _buildMethodTile(
          title: 'Online Banking (FPX)',
          subtitle: 'Maybank2u, CIMB Clicks, Bank Islam & more',
          icon: Icons.account_balance_rounded,
        ),
        const SizedBox(height: 10),
        _buildMethodTile(
          title: 'Debit / Credit Card',
          subtitle: 'Visa or Mastercard',
          icon: Icons.credit_card_rounded,
        ),
        const SizedBox(height: 10),
        _buildMethodTile(
          title: 'E-Wallet / DuitNow QR',
          subtitle: 'Touch \'n Go eWallet, GrabPay, MAE',
          icon: Icons.qr_code_2_rounded,
        ),

        const SizedBox(height: 24),

        SizedBox(
          width: double.infinity,
          height: 52,
          child: ElevatedButton(
            style: ElevatedButton.styleFrom(
              backgroundColor: ScpsColors.burntRose,
              foregroundColor: Colors.white,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
              ),
              elevation: 3,
            ),
            onPressed: _isPaying ? null : _handlePayment,
            child: _isPaying
                ? const SizedBox(
                    width: 22,
                    height: 22,
                    child: CircularProgressIndicator(
                      color: Colors.white,
                      strokeWidth: 2.5,
                    ),
                  )
                : Text(
                    'Pay Now • RM ${_totalAmount.toStringAsFixed(2)}',
                    style: const TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
          ),
        ),

        const SizedBox(height: 12),
        const Center(
          child: Text(
            'Simulated payment gateway for academic demonstration.',
            style: TextStyle(fontSize: 11, color: Colors.black45),
          ),
        ),
        const SizedBox(height: 12),
      ],
    );
  }

  Widget _buildViolationCard(Map<String, dynamic> v) {
    final status = (v['violation_status'] ?? 'Pending').toString();
    final isClamped = status == 'Clamped';
    final amount = double.tryParse(v['fine_amount'].toString()) ?? 0.0;

    return Container(
      width: double.infinity,
      margin: const EdgeInsets.only(bottom: 12),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        boxShadow: [
          BoxShadow(
            color: ScpsColors.nightBordeaux.withValues(alpha: 0.06),
            blurRadius: 8,
            offset: const Offset(0, 3),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                (v['plate_number'] ?? '-').toString(),
                style: const TextStyle(
                  fontSize: 15,
                  fontWeight: FontWeight.bold,
                  color: ScpsColors.nightBordeaux,
                ),
              ),
              Container(
                padding:
                    const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
                decoration: BoxDecoration(
                  color: isClamped
                      ? ScpsColors.dustyMauve.withValues(alpha: 0.15)
                      : ScpsColors.peachFuzz.withValues(alpha: 0.6),
                  borderRadius: BorderRadius.circular(999),
                ),
                child: Text(
                  status.toUpperCase(),
                  style: TextStyle(
                    fontSize: 10,
                    fontWeight: FontWeight.bold,
                    color: isClamped
                        ? ScpsColors.dustyMauve
                        : ScpsColors.nightBordeaux,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          Text(
            (v['violation_type'] ?? 'Unauthorized parking').toString(),
            style: const TextStyle(fontSize: 13, color: Colors.black87),
          ),
          const SizedBox(height: 4),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Text(
                'Zone: ${(v['parking_zone'] ?? '-').toString()}',
                style: const TextStyle(fontSize: 12, color: Colors.black54),
              ),
              Text(
                'RM ${amount.toStringAsFixed(2)}',
                style: const TextStyle(
                  fontSize: 14,
                  fontWeight: FontWeight.bold,
                  color: ScpsColors.burntRose,
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildMethodTile({
    required String title,
    required String subtitle,
    required IconData icon,
  }) {
    final isSelected = _selectedMethod == title;

    return InkWell(
      borderRadius: BorderRadius.circular(14),
      onTap: () => setState(() => _selectedMethod = title),
      child: Container(
        padding: const EdgeInsets.all(14),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(14),
          border: Border.all(
            color: isSelected ? ScpsColors.burntRose : Colors.black12,
            width: isSelected ? 2 : 1,
          ),
        ),
        child: Row(
          children: [
            Container(
              padding: const EdgeInsets.all(10),
              decoration: BoxDecoration(
                color: isSelected
                    ? ScpsColors.peachFuzz.withValues(alpha: 0.5)
                    : Colors.grey.shade100,
                borderRadius: BorderRadius.circular(10),
              ),
              child: Icon(
                icon,
                color: isSelected ? ScpsColors.burntRose : Colors.black54,
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    title,
                    style: const TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.bold,
                      color: ScpsColors.nightBordeaux,
                    ),
                  ),
                  Text(
                    subtitle,
                    style: const TextStyle(fontSize: 11, color: Colors.black54),
                  ),
                ],
              ),
            ),
            Radio<String>(
              value: title,
              groupValue: _selectedMethod,
              activeColor: ScpsColors.burntRose,
              onChanged: (val) {
                if (val != null) setState(() => _selectedMethod = val);
              },
            ),
          ],
        ),
      ),
    );
  }
}