"""Allow running as: python -m nsg_troubleshooter"""

try:
    from .runner import main
except ImportError:
    from nsg_troubleshooter.runner import main

main()
