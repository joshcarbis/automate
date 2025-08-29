// static/app.js - Simplified version to eliminate syntax errors
console.log('JavaScript file loading...');

// Simple test function
function testAPI() {
    console.log('testAPI function called');
    
    axios.get('/api/test')
        .then(function(response) {
            console.log('API test success:', response.data);
            showNotification('API test successful!', 'success');
            
            const debugOutput = document.getElementById('debug-output');
            if (debugOutput) {
                debugOutput.innerHTML = 'API Test: SUCCESS<br>Status: ' + response.data.status + '<br>Products: ' + response.data.products_count;
            }
        })
        .catch(function(error) {
            console.log('API test failed:', error);
            showNotification('API test failed - check console', 'error');
            
            const debugOutput = document.getElementById('debug-output');
            if (debugOutput) {
                debugOutput.innerHTML = 'API Test: FAILED<br>Error: ' + error.message;
            }
        });
}

// Simple notification function
function showNotification(message, type) {
    console.log('Showing notification:', message, type);
    
    const notification = document.getElementById('notification');
    const notificationText = document.getElementById('notification-text');
    
    if (notification && notificationText) {
        notificationText.textContent = message;
        notification.className = 'notification ' + (type || 'success');
        notification.classList.add('show');
        
        setTimeout(function() {
            notification.classList.remove('show');
        }, 5000);
    } else {
        // Fallback to alert if notification element not found
        alert(message);
    }
}

// Simple form handler
function handleCustomizeForm(event) {
    event.preventDefault();
    console.log('Form submitted!');
    
    const form = event.target;
    const formData = new FormData(form);
    
    const productKey = formData.get('product_key');
    console.log('Product key:', productKey);
    
    const customization = {};
    for (let pair of formData.entries()) {
        if (pair[0] !== 'product_key') {
            customization[pair[0]] = pair[1];
        }
    }
    console.log('Customization data:', customization);
    
    // Show processing modal
    const modal = document.getElementById('processing-modal');
    if (modal) {
        modal.classList.add('show');
    }
    
    showNotification('Starting generation...', 'success');
    
    // Send request to server
    axios.post('/api/customize', {
        product_key: productKey,
        customization: customization
    })
    .then(function(response) {
        console.log('Response received:', response.data);
        
        if (response.data.success) {
            showNotification('Model generated successfully!', 'success');
            
            setTimeout(function() {
                if (modal) {
                    modal.classList.remove('show');
                }
                showNotification('Product added to print queue!', 'success');
                
                // Redirect to dashboard
                setTimeout(function() {
                    window.location.href = '/';
                }, 2000);
            }, 2000);
        } else {
            throw new Error(response.data.error || 'Unknown error');
        }
    })
    .catch(function(error) {
        console.log('Error:', error);
        
        if (modal) {
            modal.classList.remove('show');
        }
        
        let errorMessage = 'Failed to process request';
        if (error.response && error.response.data && error.response.data.error) {
            errorMessage = error.response.data.error;
        } else if (error.message) {
            errorMessage = error.message;
        }
        
        showNotification(errorMessage, 'error');
    });
}

// Text preview function
function updateTextPreview() {
    const previewElement = document.getElementById('text-preview');
    if (!previewElement) return;

    const textInputs = document.querySelectorAll('input[type="text"]');
    let previewText = '';
    
    textInputs.forEach(function(input) {
        if (input.value.trim()) {
            previewText += input.value + ' ';
        }
    });

    previewElement.textContent = previewText.trim() || 'Enter text to see preview';
}

// Other utility functions
function openOutputFolder() {
    console.log('Opening output folder...');
    axios.get('/api/open-output-folder')
        .then(function(response) {
            if (response.data.success) {
                showNotification('Opened output folder');
            } else {
                showNotification('Failed to open output folder', 'error');
            }
        })
        .catch(function(error) {
            console.log('Error opening output folder:', error);
            showNotification('Failed to open output folder', 'error');
        });
}

function openInBambu(jobId) {
    console.log('Opening in Bambu Studio, jobId:', jobId);
    axios.get('/api/open-in-bambu/' + jobId)
        .then(function(response) {
            if (response.data.success) {
                showNotification('Opened in Bambu Studio successfully!');
                updateQueue();
            } else {
                showNotification('Failed to open in Bambu Studio', 'error');
            }
        })
        .catch(function(error) {
            console.log('Error opening in Bambu Studio:', error);
            showNotification('Failed to open in Bambu Studio', 'error');
        });
}

function cancelJob(jobId) {
    if (!confirm('Are you sure you want to cancel this job?')) {
        return;
    }
    
    console.log('Cancelling job:', jobId);
    axios.delete('/api/queue/' + jobId + '/cancel')
        .then(function(response) {
            if (response.data.success) {
                showNotification('Job cancelled successfully!');
                updateQueue();
            } else {
                showNotification('Failed to cancel job', 'error');
            }
        })
        .catch(function(error) {
            console.log('Error cancelling job:', error);
            showNotification('Failed to cancel job', 'error');
        });
}

function updateQueue() {
    axios.get('/api/queue')
        .then(function(response) {
            const queue = response.data;
            const queueContainer = document.getElementById('queue-container');
            
            if (!queueContainer) return;

            if (queue.length === 0) {
                queueContainer.innerHTML = '<div class="empty-queue"><p>No items in queue</p><p style="font-size: 0.8em; color: #7f8c8d;">Customize a product to get started</p></div>';
                return;
            }

            let html = '';
            queue.forEach(function(job) {
                let actions = '';
                if (job.status === 'ready_to_open') {
                    actions += '<button onclick="openInBambu(\'' + job.id + '\')" class="btn-small btn-primary">Open in Bambu Studio</button>';
                }
                if (job.status === 'opened_in_bambu') {
                    actions += '<span class="btn-small" style="background: #27ae60; color: white;">Opened in Bambu Studio</span>';
                }
                actions += '<button onclick="cancelJob(\'' + job.id + '\')" class="btn-small btn-danger">Cancel</button>';
                
                html += '<div class="queue-item" data-job-id="' + job.id + '">';
                html += '<div class="queue-item-name">' + job.product + '</div>';
                html += '<div class="queue-item-status">' + job.status.replace(/_/g, ' ').replace(/\b\w/g, function(l) { return l.toUpperCase(); }) + '</div>';
                html += '<div class="progress-bar"><div class="progress-fill" style="width: ' + job.progress + '%"></div></div>';
                html += '<div class="queue-actions">' + actions + '</div>';
                html += '</div>';
            });
            
            queueContainer.innerHTML = html;
        })
        .catch(function(error) {
            console.log('Error updating queue:', error);
        });
}

// Initialize when page loads
document.addEventListener('DOMContentLoaded', function() {
    console.log('DOM loaded, initializing...');
    
    // Set up form handler
    const customizeForm = document.getElementById('customizeForm');
    if (customizeForm) {
        console.log('Found customize form, setting up handler');
        customizeForm.addEventListener('submit', handleCustomizeForm);
    }
    
    // Set up text preview
    const textInputs = document.querySelectorAll('input[type="text"]');
    textInputs.forEach(function(input) {
        input.addEventListener('input', updateTextPreview);
    });
    
    // Update queue initially and then every 10 seconds
    updateQueue();
    setInterval(updateQueue, 10000);
    
    console.log('Initialization complete');
});

console.log('JavaScript file loaded successfully');