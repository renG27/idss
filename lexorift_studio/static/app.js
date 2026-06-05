const canvas = document.getElementById('screen');
const ctx = canvas.getContext('2d');
const dialogBox = document.getElementById('dialog-box');
const dialogText = document.getElementById('dialog-text');
const logConsole = document.getElementById('log-console');
const storyboardReview = document.getElementById('storyboard-review');
const btnAction = document.getElementById('btn-action');

let locations = {};
let characters = {};
let currentLogs = [];
let currentScene = 'map';
let cutsceneData = {};
let currentScenario = null; // Menyimpan hasil parsing naskah

function logMsg(msg) {
    logConsole.innerHTML += `<div>> ${msg}</div>`;
    logConsole.scrollTop = logConsole.scrollHeight;
}

// ==========================================
// 1. API CALLS (Komunikasi ke FastAPI)
// ==========================================

document.getElementById('btn-generate-map').addEventListener('click', async () => {
    logMsg("Generating procedural map...");
    const res = await fetch('/api/map/generate');
    locations = await res.json();
    logMsg("Map generated successfully.");
    renderFrame();
});

// FITUR BARU: THE SCREENWRITER PARSER
document.getElementById('btn-parse-story').addEventListener('click', async () => {
    if (Object.keys(locations).length === 0) {
        logMsg("ERROR: Generate map first!"); return;
    }

    const promptText = document.getElementById('input-prompt').value;
    const genre = document.getElementById('input-genre').value;
    
    logMsg("Sending script to AI Parser...");
    
    const res = await fetch('/api/story/parse', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ prompt: promptText || "pembunuh dan detektif", genre: genre })
    });

    const data = await res.json();
    if (data.status === "success") {
        currentScenario = data.scenario;
        
        // Menampilkan Storyboard Review ke UI
        let reviewHTML = `<strong>Story Parsed!</strong><br>Found ${currentScenario.characters.length} Actors:<br>`;
        currentScenario.characters.forEach(c => {
            reviewHTML += `- ${c.sprite} ${c.name} (${c.role})<br>`;
        });
        storyboardReview.innerHTML = reviewHTML;
        storyboardReview.style.display = 'block';
        
        logMsg(`Script parsed. Found ${currentScenario.characters.length} characters.`);
        btnAction.disabled = false; // Buka kunci tombol Action
    }
});

document.getElementById('btn-action').addEventListener('click', async () => {
    if (!currentScenario) return;

    logMsg("Running simulation engine...");
    const res = await fetch('/api/simulation/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(currentScenario)
    });

    const data = await res.json();
    if (data.status === "success") {
        currentLogs = data.logs;
        logMsg(`Simulation complete! Generated ${currentLogs.length} events.`);
        logMsg("Ready to Play Recording.");
        
        // Reset Setup Karakter Visual dari Skenario Baru
        characters = {};
        currentScenario.characters.forEach(char => {
            let loc = locations[char.location];
            characters[char.name] = { 
                x: loc ? loc.x : 400, 
                y: loc ? loc.y : 300, 
                sprite: char.sprite, 
                isFlip: false 
            };
        });
        renderFrame();
    }
});

// ==========================================
// 2. VISUAL ENGINE (Canvas Drawing & Playback)
// ==========================================

function drawProceduralMap() {
    ctx.fillStyle = "#3d5c3a"; ctx.fillRect(0, 0, canvas.width, canvas.height);
    if (Object.keys(locations).length === 0) {
        ctx.fillStyle = "white"; ctx.font = "20px monospace"; ctx.textAlign = "center";
        ctx.fillText("Ready. Generate Map first.", canvas.width/2, canvas.height/2);
        return;
    }
    
    ctx.strokeStyle = "#444"; ctx.lineWidth = 40;
    ctx.beginPath();
    let drawnLines = new Set();
    for (let key in locations) {
        let loc = locations[key];
        if (loc.connected_to) {
            loc.connected_to.forEach(targetKey => {
                let target = locations[targetKey];
                let lineId = [key, targetKey].sort().join("-");
                if (!drawnLines.has(lineId) && target) {
                    ctx.moveTo(loc.x, loc.y); ctx.lineTo(target.x, target.y);
                    drawnLines.add(lineId);
                }
            });
        }
    }
    ctx.stroke();

    for (let key in locations) {
        let loc = locations[key];
        ctx.fillStyle = loc.type === "building" ? "#7a7a7a" : "#527a4d";
        if (loc.type === "building") ctx.fillRect(loc.x - 40, loc.y - 40, 80, 80);
        else { ctx.beginPath(); ctx.arc(loc.x, loc.y, 50, 0, Math.PI * 2); ctx.fill(); }
        
        ctx.font = "30px Arial"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(loc.emoji, loc.x, loc.y - 15);
        ctx.fillStyle = "white"; ctx.font = "bold 12px monospace";
        ctx.fillText(loc.name, loc.x, loc.y + 20);
    }
}

function drawCharacters() {
    for (let key in characters) {
        let char = characters[key];
        ctx.save(); ctx.translate(char.x, char.y);
        if (char.isFlip) ctx.scale(-1, 1);
        ctx.font = "40px Arial"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(char.sprite, 0, 0); ctx.restore();
        
        ctx.fillStyle = "white"; ctx.font = "bold 14px monospace";
        ctx.shadowColor = "black"; ctx.shadowBlur = 4;
        ctx.fillText(key, char.x, char.y + 35);
        ctx.shadowBlur = 0;
    }
}

function drawCutscene() {
    ctx.fillStyle = "#111"; ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.fillStyle = "#222"; ctx.fillRect(0, canvas.height - 200, canvas.width, 200);
    
    let locName = locations[cutsceneData.location] ? locations[cutsceneData.location].name : "Unknown Area";
    ctx.fillStyle = "#555"; ctx.font = "bold 30px monospace"; ctx.textAlign = "center";
    ctx.fillText(`📍 INSIDE ${locName.toUpperCase()}`, canvas.width / 2, 80);

    let actor = characters[cutsceneData.actor];
    if (actor) {
        ctx.font = "150px Arial"; ctx.fillText(actor.sprite, canvas.width * 0.3, canvas.height / 2);
        ctx.fillStyle = "white"; ctx.font = "bold 24px monospace"; ctx.fillText(cutsceneData.actor, canvas.width * 0.3, canvas.height / 2 + 100);
    }

    let target = characters[cutsceneData.target];
    if (target) {
        ctx.save(); ctx.translate(canvas.width * 0.7, canvas.height / 2); ctx.scale(-1, 1);
        ctx.font = "150px Arial"; ctx.fillText(target.sprite, 0, 0); ctx.restore();
        ctx.fillStyle = "white"; ctx.font = "bold 24px monospace"; ctx.fillText(cutsceneData.target, canvas.width * 0.7, canvas.height / 2 + 100);
    }
}

function renderFrame() {
    if (currentScene === 'map') { drawProceduralMap(); drawCharacters(); }
    else if (currentScene === 'cutscene') { drawCutscene(); }
}

function showDialog(text) {
    dialogText.innerText = ""; dialogBox.classList.remove('hidden');
    let i = 0;
    function typeWriter() {
        if (i < text.length) { dialogText.innerHTML += text.charAt(i); i++; setTimeout(typeWriter, 35); }
    }
    typeWriter();
}

// PLAYBACK LOGIC DENGAN SMOOTH ANIMATION KEMBALI
document.getElementById('btn-play-recording').addEventListener('click', () => {
    if (currentLogs.length === 0) { logMsg("No logs to play."); return; }
    let index = 0;
    
    function processNextEvent() {
        if (index >= currentLogs.length) { 
            logMsg("Playback finished."); 
            showDialog("Simulation Complete.");
            return; 
        }
        let event = currentLogs[index];

        if (event.type === "move") {
            let char = characters[event.actor];
            let tLoc = locations[event.location];
            if (!tLoc || !char) { index++; processNextEvent(); return; }

            let startX = char.x;
            let startY = char.y;
            let targetX = tLoc.x;
            let targetY = tLoc.y;
            
            char.isFlip = targetX < startX;
            let startTime = null;

            function animateMove(timestamp) {
                if (!startTime) startTime = timestamp;
                let progress = (timestamp - startTime) / 1000; // 1 Detik perjalanan
                
                if (progress < 1) {
                    let ease = 1 - Math.pow(1 - progress, 3);
                    char.x = startX * (1 - ease) + targetX * ease;
                    char.y = startY * (1 - ease) + targetY * ease;
                    char.y -= Math.sin(progress * Math.PI * 8) * 3; // Bouncing walk
                    renderFrame();
                    requestAnimationFrame(animateMove);
                } else {
                    char.x = targetX;
                    char.y = targetY;
                    renderFrame();
                    index++;
                    setTimeout(processNextEvent, 200);
                }
            }
            requestAnimationFrame(animateMove);

        } else if (event.type === "encounter") {
            cutsceneData = { actor: event.actor, target: event.details.target, location: event.location };
            currentScene = 'cutscene'; 
            renderFrame();
            showDialog(event.details.dialogue || "*Intense stare*");
            
            setTimeout(() => {
                dialogBox.classList.add('hidden'); 
                currentScene = 'map'; 
                renderFrame();
                index++; 
                processNextEvent();
            }, 3500); // Tahan cutscene 3.5 detik
        } else {
            index++; processNextEvent();
        }
    }
    processNextEvent();
});

renderFrame();