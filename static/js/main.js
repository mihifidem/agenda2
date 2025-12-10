// JavaScript principal para Agenda Project

document.addEventListener('DOMContentLoaded', function() {
    console.log('Agenda Project cargado correctamente');
    
    // Auto-ocultar mensajes después de 5 segundos
    const messages = document.querySelectorAll('.alert');
    if (messages.length > 0) {
        setTimeout(function() {
            messages.forEach(function(message) {
                message.style.transition = 'opacity 0.5s';
                message.style.opacity = '0';
                setTimeout(function() {
                    message.remove();
                }, 500);
            });
        }, 5000);
    }
});
