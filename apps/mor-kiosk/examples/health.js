// One expression, asked every 2 seconds. The page is reloaded after about 12 seconds of anything but true.
!!document.querySelector('main') && document.readyState === 'complete'
