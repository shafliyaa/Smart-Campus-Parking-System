import 'package:flutter/material.dart';
import 'dart:convert';
import 'package:http/http.dart' as http;

class RegisterPage extends StatefulWidget {
  const RegisterPage({super.key});

  @override
  State<RegisterPage> createState() => _RegisterPageState();
}

class _RegisterPageState extends State<RegisterPage> {
  final TextEditingController _fullnameController = TextEditingController();
  final TextEditingController _emailController = TextEditingController();
  final TextEditingController _passwordController = TextEditingController();
  final TextEditingController _confirmPasswordController =
      TextEditingController();
  final TextEditingController _matricController = TextEditingController();
  final TextEditingController _facultyController = TextEditingController();

  String? _selectedRole; // Mula kosong ("Select your role")
  bool _hidePassword = true;
  bool _hideConfirmPassword = true;
  bool _isLoading = false;
  String _message = '';
  bool _isSuccess = false;

  @override
  void dispose() {
    _fullnameController.dispose();
    _emailController.dispose();
    _passwordController.dispose();
    _confirmPasswordController.dispose();
    _matricController.dispose();
    _facultyController.dispose();
    super.dispose();
  }

  Future<void> _handleRegister() async {
    final fullname = _fullnameController.text.trim();
    final email = _emailController.text.trim().toLowerCase();
    final password = _passwordController.text;
    final confirmPassword = _confirmPasswordController.text;
    final role = _selectedRole ?? '';
    final matric = _matricController.text.trim();
    final faculty = _facultyController.text.trim();

    if (fullname.isEmpty ||
        email.isEmpty ||
        password.isEmpty ||
        confirmPassword.isEmpty ||
        role.isEmpty ||
        faculty.isEmpty ||
        (role == 'Student' && matric.isEmpty)) {
      setState(() {
        _isSuccess = false;
        _message = 'Please complete all required fields.';
      });
      return;
    }

    if (password.length < 8) {
      setState(() {
        _isSuccess = false;
        _message = 'Password must contain at least 8 characters.';
      });
      return;
    }

    if (password != confirmPassword) {
      setState(() {
        _isSuccess = false;
        _message = 'Passwords do not match.';
      });
      return;
    }

    setState(() {
      _isLoading = true;
      _message = '';
    });

    final url = Uri.parse('https://quest-pike-shopper-knowledge.trycloudflare.com/api/register');

    try {
      final response = await http.post(
        url,
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'fullname': fullname,
          'email': email,
          'password': password,
          'role': role,
          'matricNumber': role == 'Student' ? matric : '',
          'faculty': faculty,
        }),
      );

      if (!mounted) return;

      final data = jsonDecode(response.body);
      final serverMessage =
          (data['message'] ?? 'Registration failed. Please try again.')
              .toString();

      if (response.statusCode == 201) {
        setState(() {
          _isSuccess = true;
          _message = serverMessage;
        });

        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(
            content: Text(serverMessage),
            backgroundColor: Colors.green.shade700,
          ),
        );

        Future.delayed(const Duration(seconds: 1), () {
          if (mounted) Navigator.pop(context);
        });
      } else {
        setState(() {
          _isSuccess = false;
          _message = serverMessage;
        });
      }
    } catch (e) {
      if (!mounted) return;
      setState(() {
        _isSuccess = false;
        _message = 'Unable to connect to backend: $e';
      });
    } finally {
      if (mounted) {
        setState(() {
          _isLoading = false;
        });
      }
    }
  }

  InputDecoration _inputDecoration({
    required String hint,
    required IconData icon,
    Widget? suffixIcon,
  }) {
    return InputDecoration(
      hintText: hint,
      prefixIcon: Icon(icon, color: const Color(0xFF8C2F39)),
      suffixIcon: suffixIcon,
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: BorderSide.none,
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(
          color: Color(0xFF8C2F39),
          width: 1.5,
        ),
      ),
    );
  }

  Widget _fieldLabel(String text) {
    return Padding(
      padding: const EdgeInsets.only(bottom: 8),
      child: Text(
        text,
        style: const TextStyle(
          fontWeight: FontWeight.w600,
          fontSize: 14,
          color: Color(0xFF461220),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFFFFF8F6),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 25, vertical: 25),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              // SCPS Header
              Center(
                child: Column(
                  children: [
                    Container(
                      height: 76,
                      width: 76,
                      decoration: BoxDecoration(
                        color: const Color(0xFF461220), // Night Bordeaux
                        borderRadius: BorderRadius.circular(22),
                      ),
                      child: const Icon(
                        Icons.local_parking_rounded,
                        color: Colors.white,
                        size: 46,
                      ),
                    ),
                    const SizedBox(height: 12),
                    const Text(
                      'SCPS',
                      style: TextStyle(
                        fontSize: 28,
                        fontWeight: FontWeight.bold,
                        color: Color(0xFF461220),
                        letterSpacing: 2,
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 28),

              const Text(
                'Create Your Account',
                style: TextStyle(
                  fontSize: 25,
                  fontWeight: FontWeight.bold,
                  color: Color(0xFF461220),
                ),
              ),
              const SizedBox(height: 6),
              const Text(
                'Register to use the Smart Campus Parking System.',
                style: TextStyle(
                  fontSize: 14,
                  color: Color(0xFF6B4E52),
                ),
              ),

              const SizedBox(height: 24),

              // Full Name
              _fieldLabel('Full Name'),
              TextField(
                controller: _fullnameController,
                decoration: _inputDecoration(
                  hint: 'Enter your full name',
                  icon: Icons.person_outline,
                ),
              ),
              const SizedBox(height: 18),

              // University Email
              _fieldLabel('University Email'),
              TextField(
                controller: _emailController,
                keyboardType: TextInputType.emailAddress,
                decoration: _inputDecoration(
                  hint: 'Enter your university email',
                  icon: Icons.email_outlined,
                ),
              ),
              const SizedBox(height: 18),

              // Password
              _fieldLabel('Password'),
              TextField(
                controller: _passwordController,
                obscureText: _hidePassword,
                decoration: _inputDecoration(
                  hint: 'Create a password',
                  icon: Icons.lock_outline,
                  suffixIcon: IconButton(
                    icon: Icon(
                      _hidePassword
                          ? Icons.visibility_off_outlined
                          : Icons.visibility_outlined,
                      color: const Color(0xFF8C2F39),
                    ),
                    onPressed: () {
                      setState(() {
                        _hidePassword = !_hidePassword;
                      });
                    },
                  ),
                ),
              ),
              const SizedBox(height: 18),

              // Confirm Password
              _fieldLabel('Confirm Password'),
              TextField(
                controller: _confirmPasswordController,
                obscureText: _hideConfirmPassword,
                decoration: _inputDecoration(
                  hint: 'Confirm your password',
                  icon: Icons.lock_reset_outlined,
                  suffixIcon: IconButton(
                    icon: Icon(
                      _hideConfirmPassword
                          ? Icons.visibility_off_outlined
                          : Icons.visibility_outlined,
                      color: const Color(0xFF8C2F39),
                    ),
                    onPressed: () {
                      setState(() {
                        _hideConfirmPassword = !_hideConfirmPassword;
                      });
                    },
                  ),
                ),
              ),
              const SizedBox(height: 18),

              // User Role
              _fieldLabel('User Role'),
              DropdownButtonFormField<String>(
                value: _selectedRole,
                hint: const Text('Select your role'),
                decoration: _inputDecoration(
                  hint: 'Select your role',
                  icon: Icons.badge_outlined,
                ),
                items: const [
                  DropdownMenuItem(value: 'Student', child: Text('Student')),
                  DropdownMenuItem(value: 'Staff', child: Text('Staff')),
                ],
                onChanged: (value) {
                  setState(() {
                    _selectedRole = value;
                  });
                },
              ),
              const SizedBox(height: 18),

              // STUDENT INFORMATION (hidden until Student is selected)
              if (_selectedRole == 'Student') ...[
                _fieldLabel('Matriculation Number'),
                TextField(
                  controller: _matricController,
                  decoration: _inputDecoration(
                    hint: 'Enter your matric number',
                    icon: Icons.numbers_outlined,
                  ),
                ),
                const SizedBox(height: 18),
              ],

              // School / Faculty
              _fieldLabel('School / Faculty'),
              TextField(
                controller: _facultyController,
                decoration: _inputDecoration(
                  hint: 'Enter your school or faculty',
                  icon: Icons.school_outlined,
                ),
              ),

              const SizedBox(height: 26),

              // Register Button
              SizedBox(
                width: double.infinity,
                height: 55,
                child: ElevatedButton(
                  onPressed: _isLoading ? null : _handleRegister,
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF461220), // Night Bordeaux
                    foregroundColor: Colors.white,
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(14),
                    ),
                  ),
                  child: _isLoading
                      ? const CircularProgressIndicator(color: Colors.white)
                      : const Text(
                          'Register',
                          style: TextStyle(
                            fontSize: 16,
                            fontWeight: FontWeight.bold,
                            letterSpacing: 0.8,
                          ),
                        ),
                ),
              ),

              // Status Message (#message)
              if (_message.isNotEmpty) ...[
                const SizedBox(height: 16),
                Center(
                  child: Text(
                    _message,
                    textAlign: TextAlign.center,
                    style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w600,
                      color: _isSuccess
                          ? Colors.green.shade700
                          : const Color(0xFF8C2F39),
                    ),
                  ),
                ),
              ],

              const SizedBox(height: 22),

              // Already have an account? Login here
              Center(
                child: Wrap(
                  alignment: WrapAlignment.center,
                  children: [
                    const Text(
                      'Already have an account? ',
                      style: TextStyle(color: Color(0xFF6B4E52)),
                    ),
                    GestureDetector(
                      onTap: () => Navigator.pop(context),
                      child: const Text(
                        'Login here',
                        style: TextStyle(
                          color: Color(0xFF8C2F39),
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ),
                  ],
                ),
              ),

              const SizedBox(height: 14),

              // Back to Home
              Center(
                child: TextButton(
                  onPressed: () => Navigator.pop(context),
                  child: const Text(
                    'Back to Home',
                    style: TextStyle(
                      color: Color(0xFF461220),
                      fontWeight: FontWeight.w600,
                    ),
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