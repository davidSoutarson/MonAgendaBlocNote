// ==========================================
// 1. CONFIGURATION DU GESTIONNAIRE
// ==========================================

const MANAGER_URL = "http://127.0.0.1:5001";

// ==========================================
// 1.1 COMMUNICATION AVEC LE GESTIONNAIRE
// ==========================================

async function managerRequest(endpoint, method = "GET") {

    try {
        const response = await fetch(`${MANAGER_URL}/${endpoint}`, {
            method: method,
            headers: {
                "X-Manager-Token": MANAGER_TOKEN
            }
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || "Erreur du gestionnaire");
        }

        return data;

    } catch (error) {
        console.error("Erreur Gestionnaire :", error);
        throw error;
    }
}
// ==========================================
// 2. INITIALISATION DE L'INTERFACE
// Attendre que le document HTML soit entièrement chargé
// avant d'exécuter le code de l'application.
// ==========================================

document.addEventListener('DOMContentLoaded', () => {
    // --- ÉTAPE 2 : NAVIGATION ---
    const navItems = document.querySelectorAll('.nav-item');
    const views = document.querySelectorAll('.view');

    // ==========================================
    // GESTION DES BOUTONS DU SERVEUR
    // ==========================================

    const startServerBtn = document.getElementById('start-server-btn');
    const stopServerBtn = document.getElementById('stop-server-btn');

    startServerBtn.addEventListener('click', startManager);
    stopServerBtn.addEventListener('click', stopManager);

    // ==========================================

    navItems.forEach(item => {
        item.addEventListener('click', () => {
            const target = item.dataset.view;
            navItems.forEach(i => i.classList.remove('active'));
            views.forEach(v => v.classList.remove('active'));
            item.classList.add('active');
            document.getElementById(`view-${target}`).classList.add('active');
        });
    });

    // --- ÉTAPE 3 : LOGIQUE DE L'AGENDA ---
    const taskInput = document.getElementById('task-input');
    const taskDate = document.getElementById('task-date');
    const taskTime = document.getElementById('task-time');
    const addTaskBtn = document.getElementById('add-task-btn');
    const taskList = document.getElementById('task-list');
    const searchAgendaInput = document.getElementById('search-agenda');
    const searchAgendaBtn = document.getElementById('search-agenda-btn');

    async function loadTasks() {
        try {
            const response = await fetch(`${SERVER_URL}/get_tasks`);
            const data = await response.json();
            taskList.innerHTML = '';
            data.tasks.forEach((task) => {
                const li = document.createElement('li');
                li.className = 'task-item';
                const dateStr = task.date ? ` (${task.date} à ${task.time})` : '';
                li.innerHTML = `<span>${task.content}${dateStr}</span> 
                                <button onclick="deleteTask(${task.id})" style="padding:5px 10px; background:#ff4757; border:none; border-radius:4px; cursor:pointer;">X</button>`;
                taskList.appendChild(li);
            });
        } catch (error) {
            console.error("Erreur Agenda:", error);
        }
    }

    async function searchTasks() {
        const query = searchAgendaInput.value;
        try {
            const response = await fetch(`${SERVER_URL}/search_tasks?q=${encodeURIComponent(query)}`);
            const data = await response.json();
            taskList.innerHTML = '';
            data.tasks.forEach((task) => {
                const li = document.createElement('li');
                li.className = 'task-item';
                const dateStr = task.date ? ` (${task.date} à ${task.time})` : '';
                li.innerHTML = `<span>${task.content}${dateStr}</span> 
                                <button onclick="deleteTask(${task.id})" style="padding:5px 10px; background:#ff4757; border:none; border-radius:4px; cursor:pointer;">X</button>`;
                taskList.appendChild(li);
            });
        } catch (error) {
            console.error("Erreur Recherche Agenda:", error);
        }
    }

    addTaskBtn.addEventListener('click', async () => {
        const content = taskInput.value.trim();
        const date = taskDate.value;
        const time = taskTime.value;
        if (content) {
            try {
                const response = await fetch(`${SERVER_URL}/add_task`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ content: content, date: date, time: time })
                });
                if (response.ok) {
                    taskInput.value = '';
                    taskDate.value = '';
                    taskTime.value = '';
                    loadTasks();
                }
            } catch (error) {
                console.error("Erreur Ajout Tâche:", error);
            }
        }
    });

    searchAgendaBtn.addEventListener('click', searchTasks);
    searchAgendaInput.addEventListener('input', () => {
        if (searchAgendaInput.value === '') {
            loadTasks();
        } else {
            searchTasks();
        }
    });

    window.deleteTask = async (id) => {
        if (confirm("Voulez-vous vraiment supprimer cette tâche ?")) {
            try {
                const response = await fetch(`${SERVER_URL}/delete_task`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ id: id })
                });
                if (response.ok) {
                    loadTasks();
                }
            } catch (error) {
                console.error("Erreur Suppression Tâche:", error);
            }
        }
    };

    // --- ÉTAPE 4 : LOGIQUE DES NOTES ---
    const themeSelect = document.getElementById('theme-select');
    const noteTextarea = document.getElementById('note-textarea');
    const saveNoteBtn = document.getElementById('save-note-btn');
    const notesContainer = document.getElementById('notes-container');
    const searchNotesInput = document.getElementById('search-notes');
    const searchNotesBtn = document.getElementById('search-notes-btn');

    async function loadNotes() {
        try {
            const response = await fetch(`${SERVER_URL}/get_notes`);
            const data = await response.json();
            notesContainer.innerHTML = '';
            data.notes.forEach(note => {
                const div = document.createElement('div');
                div.className = `note-card theme-${note.theme}`;
                div.innerHTML = `
                    <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                        <h4 style="margin:0;">${note.theme.toUpperCase()}</h4>
                        <button onclick="deleteNote(${note.id})" style="padding:5px 10px; background:#ff4757; border:none; border-radius:4px; cursor:pointer;">Supprimer</button>
                    </div>
                    <p>${note.content}</p>
                `;
                notesContainer.appendChild(div);
            });
        } catch (error) {
            console.error("Erreur Notes:", error);
        }
    }

    async function searchNotes() {
        const query = searchNotesInput.value;
        try {
            const response = await fetch(`${SERVER_URL}/search_notes?q=${encodeURIComponent(query)}`);
            const data = await response.json();
            notesContainer.innerHTML = '';
            data.notes.forEach(note => {
                const div = document.createElement('div');
                div.className = `note-card theme-${note.theme}`;
                div.innerHTML = `
                    <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                        <h4 style="margin:0;">${note.theme.toUpperCase()}</h4>
                        <button onclick="deleteNote(${note.id})" style="padding:5px 10px; background:#ff4757; border:none; border-radius:4px; cursor:pointer;">Supprimer</button>
                    </div>
                    <p>${note.content}</p>
                `;
                notesContainer.appendChild(div);
            });
        } catch (error) {
            console.error("Erreur Recherche Notes:", error);
        }
    }

    saveNoteBtn.addEventListener('click', async () => {
        const content = noteTextarea.value.trim();
        const theme = themeSelect.value;
        if (content) {
            try {
                const response = await fetch(`${SERVER_URL}/add_note`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ theme: theme, content: content })
                });
                if (response.ok) {
                    noteTextarea.value = '';
                    loadNotes();
                }
            } catch (error) {
                console.error("Erreur Enregistrement Note:", error);
            }
        }
    });

    searchNotesBtn.addEventListener('click', searchNotes);
    searchNotesInput.addEventListener('input', () => {
        if (searchNotesInput.value === '') {
            loadNotes();
        } else {
            searchNotes();
        }
    });

    window.deleteNote = async (id) => {
        if (confirm("Voulez-vous vraiment supprimer cette note ?")) {
            try {
                const response = await fetch(`${SERVER_URL}/delete_note`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ id: id })
                });
                if (response.ok) {
                    loadNotes();
                }
            } catch (error) {
                console.error("Erreur Suppression Note:", error);
            }
        }
    };

    // ==========================================
    // 5. TEST DE COMMUNICATION AVEC LE GESTIONNAIRE
    // ==========================================

    async function testManager() {
        try {
            const data = await managerRequest("status");

            console.log("Gestionnaire :", data.status);
            console.log("Serveur géré :", data.managed);

        } catch (error) {
            console.error("Gestionnaire inaccessible :", error);
        }
    }
    // ==========================================
    // 6. COMMANDES DE GESTION DU SERVEUR
    // ==========================================

    // Démarrer le serveur Flask
    async function startManager() {
        try {
            const data = await managerRequest("start", "POST");
            console.log("Démarrage :", data.message);

        } catch (error) {
            console.error("Erreur de démarrage :", error);
        }
    }

    // Arrêter le serveur Flask
    async function stopManager() {
        try {
            const data = await managerRequest("stop", "POST");
            console.log("Arrêt :", data.message);
        } catch (error) {
            console.error("Erreur d'arrêt :", error);
        }
    }

    testManager();

    loadTasks();
    loadNotes();
}); 