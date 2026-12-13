@echo off
cd /d C:\_Personal_Project\Asamai_ai_redpool\redpool

echo Removing Cisco normalizers...
del normalizers\systems\processors\cisco.py
del normalizers\systems\computer_system\cisco.py
del normalizers\systems\memory\cisco.py
del normalizers\systems\storage\cisco.py
del normalizers\systems\ethernet_interfaces\cisco.py
del normalizers\systems\network_interfaces\cisco.py
del normalizers\systems\pci_devices\cisco.py
del normalizers\systems\secure_boot\cisco.py
del normalizers\systems\bios\cisco.py
del normalizers\systems\boot_options\cisco.py
del normalizers\chassis\power\cisco.py
del normalizers\chassis\thermal\cisco.py
del normalizers\chassis\fans\cisco.py
del normalizers\chassis\drives\cisco.py
del normalizers\chassis\network_adapters\cisco.py
del normalizers\_shared\log_entry\cisco.py

echo Removing ASUS normalizers...
del normalizers\systems\processors\asus.py
del normalizers\systems\computer_system\asus.py
del normalizers\systems\memory\asus.py
del normalizers\systems\storage\asus.py
del normalizers\systems\ethernet_interfaces\asus.py
del normalizers\systems\network_interfaces\asus.py
del normalizers\systems\pci_devices\asus.py
del normalizers\systems\secure_boot\asus.py
del normalizers\systems\bios\asus.py
del normalizers\systems\boot_options\asus.py
del normalizers\chassis\power\asus.py
del normalizers\chassis\thermal\asus.py
del normalizers\chassis\fans\asus.py
del normalizers\chassis\drives\asus.py
del normalizers\chassis\network_adapters\asus.py
del normalizers\_shared\log_entry\asus.py

echo Removing integration test files...
del scripts\redpool_mock_test.py
rmdir /s /q tests\integration

echo Done.