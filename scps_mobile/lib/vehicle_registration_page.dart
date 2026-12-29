import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;

class VehicleRegistrationPage extends StatefulWidget {
  final int? userId;
  final Map<String, dynamic>? existingVehicle;

  const VehicleRegistrationPage({
    super.key,
    this.userId,
    this.existingVehicle,
  });

  @override
  State<VehicleRegistrationPage> createState() =>
      _VehicleRegistrationPageState();
}

class _VehicleRegistrationPageState extends State<VehicleRegistrationPage> {
  static const nightBordeaux = Color(0xFF461220);
  static const burntRose = Color(0xFF8C2F39);
  static const dustyMauve = Color(0xFFB23A48);
  static const powderBlush = Color(0xFFFCB9B2);
  static const peachFuzz = Color(0xFFFED0BB);
  static const bgSoft = Color(0xFFFFF8F6);

  // Ganti URL ni kalau guna Cloudflare Tunnel untuk test di phone
  final String _baseUrl = 'https://quest-pike-shopper-knowledge.trycloudflare.com';

  final _formKey = GlobalKey<FormState>();
  final _plateController = TextEditingController();
  final _brandController = TextEditingController();
  final _modelController = TextEditingController();
  final _colorController = TextEditingController();

  String? _selectedVehicleType;
  bool _isLoading = false;
  String? _message;
  bool _isSuccess = false;

  bool get _isEditMode => widget.existingVehicle != null;

  @override
  void initState() {
    super.initState();
    if (_isEditMode) {
      final v = widget.existingVehicle!;
      _plateController.text = (v['plate_number'] ?? '').toString();
      _brandController.text = (v['vehicle_brand'] ?? '').toString();
      _modelController.text = (v['vehicle_model'] ?? '').toString();
      _colorController.text = (v['vehicle_color'] ?? '').toString();
      final type = (v['vehicle_type'] ?? '').toString();
      if (type == 'Car' || type == 'Motorcycle') {
        _selectedVehicleType = type;
      }
    }
  }

  @override
  void dispose() {
    _plateController.dispose();
    _brandController.dispose();
    _modelController.dispose();
    _colorController.dispose();
    super.dispose();
  }

  Future<void> _submitVehicle() async {
    if (!_formKey.currentState!.validate()) return;

    setState(() {
      _isLoading = true;
      _message = null;
    });

    final plate = _plateController.text.trim().toUpperCase();
    final payload = {
      'user_id': widget.userId,
      'plate_number': plate,
      'vehicle_type': _selectedVehicleType ?? '',
      'vehicle_brand': _brandController.text.trim(),
      'vehicle_model': _modelController.text.trim(),
      'vehicle_color': _colorController.text.trim(),
    };

    try {
      final http.Response response;
      if (_isEditMode) {
        final vehicleId = widget.existingVehicle!['vehicle_id'];
        response = await http.put(
          Uri.parse('$_baseUrl/api/update-vehicle/$vehicleId'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode(payload),
        );
      } else {
        response = await http.post(
          Uri.parse('$_baseUrl/api/register-vehicle'),
          headers: {'Content-Type': 'application/json'},
          body: jsonEncode(payload),
        );
      }

      final data = jsonDecode(response.body);
      if (!mounted) return;

      if (response.statusCode == 200 || response.statusCode == 201) {
        setState(() {
          _isSuccess = true;
          _message = data['message']?.toString() ??
              (_isEditMode
                  ? 'Vehicle updated successfully!'
                  : 'Vehicle registered successfully!');
        });

        Future.delayed(const Duration(seconds: 1), () {
          if (mounted) {
            Navigator.pop(context, true);
          }
        });
      } else {
        setState(() {
          _isSuccess = false;
          _message = data['message']?.toString() ??
              'Request failed (${response.statusCode}).';
        });
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isSuccess = false;
        _message = 'Ralat sambungan ke backend: $e';
      });
    } finally {
      if (mounted) {
        setState(() => _isLoading = false);
      }
    }
  }

  InputDecoration _inputDecoration({
    required String hint,
    required IconData icon,
  }) {
    return InputDecoration(
      hintText: hint,
      prefixIcon: Icon(icon, color: burntRose),
      filled: true,
      fillColor: Colors.white,
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: peachFuzz),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: burntRose, width: 1.5),
      ),
      errorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: dustyMauve),
      ),
      focusedErrorBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(12),
        borderSide: const BorderSide(color: dustyMauve, width: 1.5),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: bgSoft,
      appBar: AppBar(
        backgroundColor: nightBordeaux,
        foregroundColor: Colors.white,
        elevation: 0,
        title: Text(
          _isEditMode ? 'Update Vehicle' : 'Vehicle Registration',
          style: const TextStyle(fontWeight: FontWeight.bold),
        ),
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // WELCOME BANNER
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
                child: Row(
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            _isEditMode
                                ? 'Update Vehicle'
                                : 'Vehicle Registration',
                            style: const TextStyle(
                              color: Colors.white,
                              fontSize: 21,
                              fontWeight: FontWeight.bold,
                            ),
                          ),
                          const SizedBox(height: 6),
                          Text(
                            _isEditMode
                                ? 'Edit your vehicle details and save changes.'
                                : 'Register your vehicle to use campus parking facilities.',
                            style: const TextStyle(
                              color: peachFuzz,
                              fontSize: 13,
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(width: 10),
                    const Text('🚗', style: TextStyle(fontSize: 38)),
                  ],
                ),
              ),

              const SizedBox(height: 20),

              Text(
                _isEditMode
                    ? '✏️ Edit Vehicle Details'
                    : '📝 Register a New Vehicle',
                style: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.bold,
                  color: nightBordeaux,
                ),
              ),
              const SizedBox(height: 12),

              // FORM CARD
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(18),
                decoration: BoxDecoration(
                  color: Colors.white,
                  borderRadius: BorderRadius.circular(18),
                  border: Border.all(color: peachFuzz),
                  boxShadow: [
                    BoxShadow(
                      color: nightBordeaux.withValues(alpha: 0.05),
                      blurRadius: 8,
                      offset: const Offset(0, 3),
                    ),
                  ],
                ),
                child: Form(
                  key: _formKey,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const _FieldLabel('Vehicle Plate Number'),
                      TextFormField(
                        controller: _plateController,
                        textCapitalization: TextCapitalization.characters,
                        decoration: _inputDecoration(
                          hint: 'e.g. ABC1234',
                          icon: Icons.confirmation_number_outlined,
                        ),
                        validator: (val) => (val == null || val.trim().isEmpty)
                            ? 'Please enter vehicle plate number.'
                            : null,
                      ),
                      const SizedBox(height: 16),

                      const _FieldLabel('Vehicle Type'),
                      DropdownButtonFormField<String>(
                        value: _selectedVehicleType,
                        decoration: _inputDecoration(
                          hint: 'Select vehicle type',
                          icon: Icons.category_outlined,
                        ),
                        items: const [
                          DropdownMenuItem(value: 'Car', child: Text('Car')),
                          DropdownMenuItem(
                            value: 'Motorcycle',
                            child: Text('Motorcycle'),
                          ),
                        ],
                        onChanged: (val) =>
                            setState(() => _selectedVehicleType = val),
                        validator: (val) => (val == null || val.isEmpty)
                            ? 'Please select vehicle type.'
                            : null,
                      ),
                      const SizedBox(height: 16),

                      const _FieldLabel('Vehicle Brand'),
                      TextFormField(
                        controller: _brandController,
                        decoration: _inputDecoration(
                          hint: 'e.g. Perodua',
                          icon: Icons.directions_car_outlined,
                        ),
                        validator: (val) => (val == null || val.trim().isEmpty)
                            ? 'Please enter vehicle brand.'
                            : null,
                      ),
                      const SizedBox(height: 16),

                      const _FieldLabel('Vehicle Model'),
                      TextFormField(
                        controller: _modelController,
                        decoration: _inputDecoration(
                          hint: 'e.g. Myvi',
                          icon: Icons.drive_eta_outlined,
                        ),
                        validator: (val) => (val == null || val.trim().isEmpty)
                            ? 'Please enter vehicle model.'
                            : null,
                      ),
                      const SizedBox(height: 16),

                      const _FieldLabel('Vehicle Colour'),
                      TextFormField(
                        controller: _colorController,
                        decoration: _inputDecoration(
                          hint: 'e.g. White',
                          icon: Icons.color_lens_outlined,
                        ),
                        validator: (val) => (val == null || val.trim().isEmpty)
                            ? 'Please enter vehicle colour.'
                            : null,
                      ),
                      const SizedBox(height: 22),

                      SizedBox(
                        width: double.infinity,
                        height: 50,
                        child: ElevatedButton(
                          onPressed: _isLoading ? null : _submitVehicle,
                          style: ElevatedButton.styleFrom(
                            backgroundColor: burntRose,
                            foregroundColor: Colors.white,
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(12),
                            ),
                          ),
                          child: _isLoading
                              ? const SizedBox(
                                  height: 22,
                                  width: 22,
                                  child: CircularProgressIndicator(
                                    color: Colors.white,
                                    strokeWidth: 2.5,
                                  ),
                                )
                              : Text(
                                  _isEditMode
                                      ? 'Save Changes'
                                      : 'Register Vehicle',
                                  style: const TextStyle(
                                    fontSize: 15,
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                        ),
                      ),

                      if (_message != null) ...[
                        const SizedBox(height: 14),
                        Container(
                          width: double.infinity,
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            color: _isSuccess
                                ? peachFuzz.withValues(alpha: 0.4)
                                : powderBlush.withValues(alpha: 0.45),
                            borderRadius: BorderRadius.circular(10),
                            border: Border.all(
                              color: _isSuccess ? burntRose : dustyMauve,
                            ),
                          ),
                          child: Text(
                            _message!,
                            textAlign: TextAlign.center,
                            style: const TextStyle(
                              color: nightBordeaux,
                              fontWeight: FontWeight.w600,
                              fontSize: 13,
                            ),
                          ),
                        ),
                      ],
                    ],
                  ),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _FieldLabel extends StatelessWidget {
  final String text;
  const _FieldLabel(this.text);

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 6),
      child: Text(
        text,
        style: const TextStyle(
          fontSize: 13,
          fontWeight: FontWeight.w600,
          color: _VehicleRegistrationPageState.nightBordeaux,
        ),
      ),
    );
  }
}