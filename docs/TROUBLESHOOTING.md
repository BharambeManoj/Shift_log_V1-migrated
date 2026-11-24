# ShiftLog Pro — Production Troubleshooting Guide

A quick reference guide for resolving common operational, database, and network issues on the Linux VM.

---

## 1. Quick Diagnostic Checklist

Run these five commands from the VM terminal (`rbadmin_app1@chkvm00048`):

```bash
# 1. Is the service running?
sudo systemctl status shiftlog

# 2. Is port 8443 listening?
sudo ss -tlpn | grep 8443

# 3. Is MariaDB running and listening on 3306?
sudo systemctl status mariadb
sudo ss -tlpn | grep 3306

# 4. What do the live logs say?
sudo journalctl -u shiftlog -n 50 --no-pager

# 5. Can curl reach the internal health check?
curl -s http://127.0.0.1:8443/api/health
```

---

## 2. Common Scenarios & Resolutions

### Scenario 1: Port 8443 is Already in Use
**Symptom**: `ERROR: [Errno 98] Address already in use: ('0.0.0.0', 8443)`
- **Solution**:
  ```bash
  # Identify process holding port 8443
  sudo ss -tulpn | grep 8443
  
  # Terminate conflicting process
  sudo kill -9 <PID>
  
  # Remove leftover PID file if present
  rm -f /opt/shiftlog/shiftlog.pid
  
  # Restart service
  sudo systemctl restart shiftlog
  ```

---

### Scenario 2: MariaDB Database Connection Refused
**Symptom**: `database: unhealthy: (2003, "Can't connect to MySQL server on '127.0.0.1' (111)")`
- **Solution**:
  ```bash
  # Check MariaDB service status
  sudo systemctl status mariadb
  
  # If stopped, start it
  sudo systemctl enable --now mariadb
  
  # Test direct CLI connection
  mysql -u shift_app -p'ShiftApp@2026Secure!' -h 127.0.0.1 shift_logbook -e "SELECT 1;"
  ```

---

### Scenario 3: MariaDB Access Denied (Error 1045)
**Symptom**: `Access denied for user 'shift_app'@'localhost'`
- **Solution**:
  The password in `/opt/shiftlog/.env` does not match the MariaDB grant table.
  ```bash
  sudo mysql -u root -p
  ```
  Run:
  ```sql
  ALTER USER 'shift_app'@'localhost' IDENTIFIED BY 'ShiftApp@2026Secure!';
  ALTER USER 'shift_app'@'127.0.0.1' IDENTIFIED BY 'ShiftApp@2026Secure!';
  FLUSH PRIVILEGES;
  EXIT;
  ```

---

### Scenario 4: Web Browser Shows "Site Cannot Be Reached"
**Symptom**: Browser times out trying to connect to `http://10.168.159.236:8443/login`
- **Cause**: Linux firewall is blocking external access to TCP port 8443.
- **Solution**:
  ```bash
  # For RHEL / CentOS (firewalld):
  sudo firewall-cmd --zone=public --add-port=8443/tcp --permanent
  sudo firewall-cmd --reload
  sudo firewall-cmd --list-ports | grep 8443
  
  # For Ubuntu / Debian (ufw):
  sudo ufw allow 8443/tcp
  sudo ufw reload
  ```

---

### Scenario 5: Stale PID File Preventing Application Boot
**Symptom**: `[ERROR] An instance of ShiftLog is already running with PID XXXX.`
- **Cause**: An abrupt server reboot or hard kill left `/opt/shiftlog/shiftlog.pid` on disk.
- **Solution**:
  ```bash
  # Check if PID is really running
  ps aux | grep run.py
  
  # If not running, delete stale PID file:
  rm -f /opt/shiftlog/shiftlog.pid
  
  # Start application
  sudo systemctl start shiftlog
  ```

---

### Scenario 6: Frontend Displays 404 or Blank Screen
**Symptom**: Navigating to `http://10.168.159.236:8443/login` shows 404 Not Found.
- **Cause**: The pre-built frontend distribution is missing from `/opt/shiftlog/frontend/dist`.
- **Solution**:
  Verify files exist:
  ```bash
  ls -la /opt/shiftlog/frontend/dist/
  # Expected: index.html, assets/, bosch-logo.svg
  ```
  If missing, ensure the complete `shiftlog_deployment.zip` was extracted and file permissions are 755:
  ```bash
  chmod -R 755 /opt/shiftlog/frontend/dist
  sudo systemctl restart shiftlog
  ```

---

## 3. Logs & Process Monitoring

| What to Check | Command |
|---|---|
| Live systemd log | `journalctl -u shiftlog -f` |
| Filter for errors | `journalctl -u shiftlog -p err -n 50 --no-pager` |
| View MariaDB error log | `sudo tail -n 50 /var/log/mariadb/mariadb.log` |
| Check memory & CPU usage | `top -p $(pgrep -f "python.*run.py")` |
| Check disk space | `df -h /opt` |
