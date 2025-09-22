#!/usr/bin/env python3
"""
NextStep Advisor Platform - Installation Test Script
This script verifies that all required components are properly installed and configured.
"""

import sys
import os
import importlib.util

def test_python_version():
    """Test Python version compatibility"""
    print("🔍 Checking Python version...")
    version = sys.version_info
    if version.major == 3 and version.minor >= 8:
        print(f"   ✅ Python {version.major}.{version.minor}.{version.micro} - Compatible")
        return True
    else:
        print(f"   ❌ Python {version.major}.{version.minor}.{version.micro} - Requires Python 3.8+")
        return False

def test_required_modules():
    """Test if all required modules can be imported"""
    print("\n🔍 Checking required Python modules...")

    required_modules = [
        ('Flask', 'flask'),
        ('Werkzeug', 'werkzeug'),
        ('Jinja2', 'jinja2'),
        ('SQLite3', 'sqlite3')
    ]

    all_good = True

    for name, module in required_modules:
        try:
            spec = importlib.util.find_spec(module)
            if spec is not None:
                print(f"   ✅ {name} - Available")
            else:
                print(f"   ❌ {name} - Not found")
                all_good = False
        except ImportError:
            print(f"   ❌ {name} - Import error")
            all_good = False

    return all_good

def test_file_structure():
    """Test if all required files are present"""
    print("\n🔍 Checking file structure...")

    required_files = [
        'app.py',
        'requirements.txt',
        'README.md',
        'templates/base.html',
        'templates/index.html',
        'templates/login.html',
        'templates/register.html',
        'templates/dashboard.html',
        'templates/assessment.html',
        'templates/resume.html',
        'templates/resume_results.html',
        'templates/recommendations.html',
        'templates/profile.html',
        'templates/404.html',
        'templates/500.html',
        'static/css/style.css',
        'static/js/main.js'
    ]

    all_good = True

    for file_path in required_files:
        if os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            print(f"   ✅ {file_path} - Present ({file_size:,} bytes)")
        else:
            print(f"   ❌ {file_path} - Missing")
            all_good = False

    return all_good

def test_directories():
    """Test if required directories exist or can be created"""
    print("\n🔍 Checking directories...")

    directories = ['templates', 'static', 'static/css', 'static/js', 'uploads']

    all_good = True

    for directory in directories:
        if os.path.exists(directory):
            print(f"   ✅ {directory}/ - Present")
        else:
            try:
                os.makedirs(directory, exist_ok=True)
                print(f"   ✅ {directory}/ - Created")
            except Exception as e:
                print(f"   ❌ {directory}/ - Cannot create: {e}")
                all_good = False

    return all_good

def test_flask_import():
    """Test Flask application import"""
    print("\n🔍 Testing Flask application import...")

    try:
        # Test if we can import the Flask app
        import app
        print("   ✅ Flask application imports successfully")

        # Test if database initialization works
        if hasattr(app, 'init_database'):
            print("   ✅ Database initialization function available")
        else:
            print("   ❌ Database initialization function missing")
            return False

        return True

    except ImportError as e:
        print(f"   ❌ Flask application import failed: {e}")
        return False
    except Exception as e:
        print(f"   ❌ Flask application error: {e}")
        return False

def run_tests():
    """Run all tests and provide summary"""
    print("🚀 NextStep Advisor Platform - Installation Test")
    print("=" * 60)

    tests = [
        ("Python Version", test_python_version),
        ("Required Modules", test_required_modules),
        ("File Structure", test_file_structure),
        ("Directories", test_directories),
        ("Flask Application", test_flask_import)
    ]

    passed = 0
    total = len(tests)

    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                print(f"\n⚠️  {test_name} test failed!")
        except Exception as e:
            print(f"\n❌ {test_name} test error: {e}")

    print("\n" + "=" * 60)
    print(f"📊 Test Results: {passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All tests passed! Your NextStep Advisor installation is ready.")
        print("\nNext steps:")
        print("1. Run: python app.py")
        print("2. Open: http://localhost:5000")
        print("3. Create your account and start your career journey!")
        return True
    else:
        print(f"\n⚠️  {total - passed} test(s) failed. Please check the issues above.")
        print("\n💡 Common solutions:")
        print("• Install missing modules: pip install -r requirements.txt")
        print("• Check file permissions and extract all files")
        print("• Ensure you're in the correct directory")
        print("• Update Python to version 3.8 or higher")
        return False

if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)
