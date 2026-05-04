import subprocess
import sys
import os

# Required dependencies list
REQUIRED_PACKAGES = [
    "matplotlib>=3.5.0",
    "pandas>=1.3.0", 
    "numpy>=1.21.0",
    "PyQt5>=5.15.0"
]

def install_packages():
    """Install dependencies using pip"""
    try:
        # First try to install from requirements.txt if it exists
        requirements_path = os.path.join(os.path.dirname(__file__), "..", "requirements.txt")
        
        if os.path.exists(requirements_path):
            print("Installing dependencies from requirements.txt...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", requirements_path])
        else:
            print("requirements.txt file not found. Installing dependencies directly...")
            # Install each package individually
            for package in REQUIRED_PACKAGES:
                print(f"Installing {package}...")
                subprocess.check_call([sys.executable, "-m", "pip", "install", package])
        
        print("All dependencies have been installed successfully.")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"Error installing dependencies: {e}")
        print("\n Alternative solutions:")
        print("   1. Run: pip install matplotlib pandas numpy PyQt5")
        print("   2. Verify that you have administrator permissions")
        print("   3. Use a virtual environment (venv or conda)")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

def check_packages():
    """Check if dependencies are installed..."""
    missing_packages = []
    
    try:
        import matplotlib
        print(" matplotlib is installed!")
    except ImportError:
        missing_packages.append("matplotlib")
    
    try:
        import pandas
        print(" pandas is installed!")
    except ImportError:
        missing_packages.append("pandas")
    
    try:
        import numpy
        print(" numpy is installed!")
    except ImportError:
        missing_packages.append("numpy")
    
    try:
        import PyQt5
        print(" PyQt5 is installed!")
    except ImportError:
        missing_packages.append("PyQt5")
    
    if missing_packages:
        print(f"\nMissing packages: {', '.join(missing_packages)}")
        return False
    else:
        print("\nAll dependencies are available!")
        return True

if __name__ == "__main__":
    print(" Dependencies Installer - Graphic Heatmap GUI")
    print("=" * 50)
    
    print("\n Checking current dependencies...")
    if check_packages():
        print(" No additional installation needed.")
    else:
        print("\n Starting installation...")
        success = install_packages()
        
        if success:
            print("\nFinal verification:")
            check_packages()
        else:
            print("\n If the problem persists, try:")
            print("   • python -m pip install --upgrade pip")
            print("   • python -m pip install --user matplotlib pandas numpy PyQt5")