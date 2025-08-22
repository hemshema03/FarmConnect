// Notification system for FarmConnect
(function() {
    'use strict';

    // Configuration
    const POLLING_INTERVAL = 30000; // 30 seconds
    const MAX_NOTIFICATION_DISPLAY = 5;
    
    // DOM elements
    let notificationBadge = null;
    let notificationList = null;
    let pollingTimer = null;
    
    // Initialize notification system
    function initNotifications() {
        notificationBadge = document.getElementById('notification-badge');
        notificationList = document.getElementById('notification-list');
        
        if (!notificationBadge || !notificationList) {
            console.log('Notification elements not found');
            return;
        }
        
        // Start polling for notifications
        startPolling();
        
        // Initial load
        fetchNotifications();
    }
    
    // Start polling for new notifications
    function startPolling() {
        if (pollingTimer) {
            clearInterval(pollingTimer);
        }
        
        pollingTimer = setInterval(() => {
            fetchNotifications();
        }, POLLING_INTERVAL);
    }
    
    // Stop polling
    function stopPolling() {
        if (pollingTimer) {
            clearInterval(pollingTimer);
            pollingTimer = null;
        }
    }
    
    // Fetch notifications from server
    async function fetchNotifications() {
        try {
            const response = await fetch('/orders/api/notifications');
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            updateNotificationUI(data);
            
        } catch (error) {
            console.error('Error fetching notifications:', error);
            // Retry after a longer interval on error
            setTimeout(fetchNotifications, POLLING_INTERVAL * 2);
        }
    }
    
    // Update notification UI
    function updateNotificationUI(data) {
        if (!data || typeof data.unread_count === 'undefined') {
            return;
        }
        
        // Update badge
        updateNotificationBadge(data.unread_count);
        
        // Update dropdown list
        updateNotificationList(data.notifications || []);
    }
    
    // Update notification badge
    function updateNotificationBadge(count) {
        if (!notificationBadge) return;
        
        if (count > 0) {
            notificationBadge.textContent = count > 99 ? '99+' : count.toString();
            notificationBadge.style.display = 'inline-block';
            
            // Add visual indicator for new notifications
            if (count > parseInt(notificationBadge.dataset.lastCount || '0')) {
                animateBadge();
            }
            
            notificationBadge.dataset.lastCount = count.toString();
        } else {
            notificationBadge.style.display = 'none';
            notificationBadge.dataset.lastCount = '0';
        }
    }
    
    // Animate notification badge
    function animateBadge() {
        if (!notificationBadge) return;
        
        notificationBadge.classList.add('animate-pulse');
        setTimeout(() => {
            notificationBadge.classList.remove('animate-pulse');
        }, 1000);
    }
    
    // Update notification dropdown list
    function updateNotificationList(notifications) {
        if (!notificationList) return;
        
        // Clear current list
        notificationList.innerHTML = '';
        
        if (notifications.length === 0) {
            const emptyItem = document.createElement('li');
            emptyItem.innerHTML = '<a class="dropdown-item text-muted" href="#">No new notifications</a>';
            notificationList.appendChild(emptyItem);
            return;
        }
        
        // Add notifications (limit to MAX_NOTIFICATION_DISPLAY)
        notifications.slice(0, MAX_NOTIFICATION_DISPLAY).forEach(notification => {
            const listItem = createNotificationItem(notification);
            notificationList.appendChild(listItem);
        });
        
        // Add "view all" link if there are more notifications
        if (notifications.length > MAX_NOTIFICATION_DISPLAY) {
            const viewAllItem = document.createElement('li');
            viewAllItem.innerHTML = '<hr class="dropdown-divider">';
            notificationList.appendChild(viewAllItem);
        }
    }
    
    // Create notification item element
    function createNotificationItem(notification) {
        const listItem = document.createElement('li');
        
        const isUnread = !notification.is_read;
        const unreadClass = isUnread ? 'fw-bold' : '';
        const unreadIndicator = isUnread ? '<span class="badge bg-success ms-2">New</span>' : '';
        
        listItem.innerHTML = `
            <a class="dropdown-item ${unreadClass}" href="/orders/notifications" 
               data-notification-id="${notification.id}">
                <div class="d-flex justify-content-between align-items-start">
                    <div class="flex-grow-1">
                        <h6 class="mb-1">${escapeHtml(notification.title)}</h6>
                        <p class="mb-1 small text-muted">${escapeHtml(notification.message.substring(0, 80))}${notification.message.length > 80 ? '...' : ''}</p>
                        <small class="text-muted">${formatTimeAgo(notification.created_at)}</small>
                    </div>
                    ${unreadIndicator}
                </div>
            </a>
        `;
        
        return listItem;
    }
    
    // Format time ago
    function formatTimeAgo(dateString) {
        const date = new Date(dateString);
        const now = new Date();
        const diff = now - date;
        
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(diff / 3600000);
        const days = Math.floor(diff / 86400000);
        
        if (minutes < 1) {
            return 'Just now';
        } else if (minutes < 60) {
            return `${minutes}m ago`;
        } else if (hours < 24) {
            return `${hours}h ago`;
        } else if (days < 7) {
            return `${days}d ago`;
        } else {
            return date.toLocaleDateString();
        }
    }
    
    // Escape HTML to prevent XSS
    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }
    
    // Show toast notification for new items
    function showToastNotification(message, type = 'success') {
        // Create toast element
        const toast = document.createElement('div');
        toast.className = `toast align-items-center text-white bg-${type} border-0`;
        toast.setAttribute('role', 'alert');
        toast.setAttribute('aria-live', 'assertive');
        toast.setAttribute('aria-atomic', 'true');
        
        toast.innerHTML = `
            <div class="d-flex">
                <div class="toast-body">
                    ${escapeHtml(message)}
                </div>
                <button type="button" class="btn-close btn-close-white me-2 m-auto" 
                        data-bs-dismiss="toast" aria-label="Close"></button>
            </div>
        `;
        
        // Add to toast container or create one
        let toastContainer = document.querySelector('.toast-container');
        if (!toastContainer) {
            toastContainer = document.createElement('div');
            toastContainer.className = 'toast-container position-fixed bottom-0 end-0 p-3';
            document.body.appendChild(toastContainer);
        }
        
        toastContainer.appendChild(toast);
        
        // Initialize and show toast
        const bsToast = new bootstrap.Toast(toast, {
            autohide: true,
            delay: 5000
        });
        bsToast.show();
        
        // Remove from DOM after hiding
        toast.addEventListener('hidden.bs.toast', () => {
            toast.remove();
        });
    }
    
    // Handle page visibility changes
    function handleVisibilityChange() {
        if (document.hidden) {
            stopPolling();
        } else {
            startPolling();
            fetchNotifications(); // Immediate fetch when page becomes visible
        }
    }
    
    // Handle online/offline status
    function handleOnlineStatus() {
        if (navigator.onLine) {
            startPolling();
            fetchNotifications();
        } else {
            stopPolling();
        }
    }
    
    // Add CSS for animations
    function addNotificationStyles() {
        const style = document.createElement('style');
        style.textContent = `
            @keyframes pulse {
                0% { transform: scale(1); }
                50% { transform: scale(1.1); }
                100% { transform: scale(1); }
            }
            
            .animate-pulse {
                animation: pulse 0.5s ease-in-out 2;
            }
            
            .toast-container {
                z-index: 1055;
            }
        `;
        document.head.appendChild(style);
    }
    
    // Initialize when DOM is loaded
    document.addEventListener('DOMContentLoaded', function() {
        addNotificationStyles();
        initNotifications();
        
        // Handle page visibility changes
        document.addEventListener('visibilitychange', handleVisibilityChange);
        
        // Handle online/offline status
        window.addEventListener('online', handleOnlineStatus);
        window.addEventListener('offline', handleOnlineStatus);
        
        // Clean up on page unload
        window.addEventListener('beforeunload', function() {
            stopPolling();
        });
    });
    
    // Expose API for manual refresh
    window.FarmConnectNotifications = {
        refresh: fetchNotifications,
        start: startPolling,
        stop: stopPolling
    };
    
})();
