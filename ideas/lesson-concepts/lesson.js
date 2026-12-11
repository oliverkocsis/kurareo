// Source dialogue and writing model from curriculum/dutch/b1/lessons.yaml (midb1.002 v3).
const dialogue = [
  ["Mila", "Goedemorgen, u spreekt met Mila Vos. Ik huur een appartement van u aan de Parkstraat. Ik wil graag een probleem melden. Sinds gisteravond ligt er water op de vloer in de keuken."],
  ["Verhuurder", "Goedemorgen. Weet u waar het water vandaan komt?"],
  ["Mila", "Ik denk dat de leiding onder de gootsteen lekt. Als ik de kraan gebruik, druppelt er water in het kastje. Ik heb er nu een bak onder gezet. Kunt u iemand sturen om te kijken?"],
  ["Verhuurder", "Ja, ik bel meteen een monteur. Ik weet nog niet of hij vandaag tijd heeft. Wanneer bent u thuis?"],
  ["Mila", "Vandaag ben ik er na drie uur. Kunt u mij laten weten of hij dan langskomt?"],
  ["Verhuurder", "Zeker. Zodra ik hem gesproken heb, bel ik u terug."],
];

const appointment = {
  phase: "Begrijpen",
  title: "Wat belooft de verhuurder?",
  options: [
    "De monteur belt Mila om precies drie uur.",
    "De monteur komt morgen langs.",
    "De verhuurder belt Mila terug nadat hij met de monteur heeft gesproken.",
  ],
  answer: 2,
  feedback: "De verhuurder belooft terug te bellen. Het tijdstip van het bezoek is nog onbekend.",
  retry: "Lees de laatste beurt van de verhuurder. Wie gaat er bellen?",
};

const status = {
  phase: "Begrijpen",
  title: "Wat zet je op de werkbon?",
  prompt: "Je collega neemt de melding over. Welke status helpt diegene om de juiste volgende stap te zetten?",
  options: ["Bezoek bevestigd om 15.00 uur", "Terugbelactie open", "Bewoner belt zelf de monteur"],
  answer: 1,
  feedback: "Je collega weet nu dat Mila nog teruggebeld moet worden nadat de verhuurder met de monteur heeft gesproken.",
  retry: [
    "Hierdoor denkt je collega dat het bezoek al vaststaat. Heeft de monteur een tijd bevestigd?",
    "",
    "Hierdoor wacht je collega op Mila. Wie zou de monteur bellen?",
  ],
};

const evidence = {
  phase: "Begrijpen",
  title: "Waar staat dat het bezoek nog niet vastligt?",
  prompt: "Wijs de spreekbeurt aan waarin je leest dat de monteur misschien vandaag kan komen.",
  evidence: true,
  answer: 3,
  feedback: "‘Ik weet nog niet of hij vandaag tijd heeft’ laat zien dat het bezoek nog onzeker is.",
  retry: "Zoek de uitspraak over de beschikbaarheid van de monteur. Mila vertelt ook wanneer zij zelf thuis is.",
};

const recall = {
  phase: "Begrijpen",
  title: "Wat gebeurt er na dit gesprek?",
  prompt: "Schrijf uit je hoofd twee korte zinnen. Wat gaat de verhuurder doen en wat is nog onzeker?",
  label: "Jouw reconstructie",
  model: "De verhuurder belt Mila terug nadat hij met de monteur heeft gesproken. Het is nog niet zeker of de monteur vandaag tijd heeft.",
  rubric: [
    "Je maakt duidelijk dat de verhuurder Mila terugbelt.",
    "Je laat open of de monteur vandaag langskomt.",
  ],
  replay: [3, 5],
};

const vocabulary = {
  phase: "Woordenschat",
  title: "Een probleem doorgeven",
  prompt: "Vul de zin aan met het werkwoord dat Mila gebruikt.",
  label: "Ik wil graag een probleem …",
  answers: ["melden"],
  feedback: "Met ‘een probleem melden’ breng je iemand officieel op de hoogte.",
  retry: "Welk werkwoord gebruikt Mila als ze aan het begin van het gesprek zegt waarom ze belt?",
  hint: "Think of the Dutch verb for ‘to report’ a problem.",
};

const grammar = {
  phase: "Zinnen bouwen",
  title: "Lekt de kraan nog?",
  prompt: "Maak de vraag beleefder. Begin met ‘Kunt u mij laten weten of’ en schrijf de hele zin.",
  label: "Jouw vraag",
  answers: [
    "Kunt u mij laten weten of de kraan nog lekt?",
    "Kunt u me laten weten of de kraan nog lekt?",
  ],
  feedback: "Na ‘of’ staat het onderwerp ‘de kraan’ vooraan in de bijzin en komt ‘lekt’ helemaal achteraan.",
  retry: "Kijk naar het stukje na ‘of’. Begin met het onderwerp en zet ‘lekt’ achter ‘nog’.",
  hint: "After ‘of’, put ‘de kraan’ first and ‘lekt’ at the end of the clause.",
};

const writing = {
  phase: "Toepassen",
  title: "Schrijf aan je verhuurder",
  prompt: "Het licht in de gezamenlijke hal doet het niet. De monteur kan alleen naar binnen als een bewoner de buitendeur opent. Schrijf een kort bericht van ongeveer 40–60 woorden. Leg uit wat er mis is, vraag beleefd om hulp en noem wanneer je thuis bent om de deur te openen.",
  label: "Jouw bericht",
  model: `Beste meneer De Boer,

Ik wil graag melden dat het licht in de gezamenlijke hal sinds gisteren niet meer werkt. 's Avonds is het daar erg donker. Kunt u mij laten weten of er iemand kan komen kijken? Morgen ben ik na vier uur thuis en kan ik de deur opendoen.

Met vriendelijke groet,
Sam Bakker`,
  rubric: [
    "De verhuurder weet wat er mis is en waar.",
    "Je vraagt beleefd of iemand kan komen kijken.",
    "De verhuurder weet wanneer je de deur kunt openen.",
  ],
};

const concept = document.body.className;
const comprehension = {
  leesruimte: [appointment],
  werkbon: [status, evidence],
  lichtkegel: [recall],
};
const exercises = [...comprehension[concept], vocabulary, grammar, writing];
const phases = ["Lezen", "Begrijpen", "Woordenschat", "Zinnen bouwen", "Toepassen"];
const lesson = document.querySelector("#lesson");
const progress = document.querySelector("#progress");

let response;
let step = -1;
let turn = 0;
let ticketStatus = false;

function action(label, name, className = "primary") {
  return `<button class="${className}" type="button" data-action="${name}">${label}</button>`;
}

function transcript(indices = dialogue.map((_, index) => index)) {
  return `<div class="transcript">${indices.map((index) => {
    const [speaker, line] = dialogue[index];
    return `<div class="turn"><span class="speaker">${speaker}</span><p>${line}</p></div>`;
  }).join("")}</div>`;
}

function fold(label, content) {
  return `<details class="fold"><summary>${label}</summary><div>${content}</div></details>`;
}

function title(text) {
  return `<h1 tabindex="-1">${text}</h1>`;
}

function lightReading(start) {
  const [speaker, line] = dialogue[turn];
  return `<section class="light-reading">
    ${title("Een probleem in huis")}
    <div class="light-stage">
      <div class="spotlight" role="group" tabindex="-1"
          aria-label="Spreekbeurt ${turn + 1} van ${dialogue.length}, ${speaker}" aria-describedby="voice">
        <span class="speaker" aria-hidden="true">${speaker}</span>
        <p class="voice" id="voice">${line}</p>
      </div>
      <div class="scene-controls">
        <button type="button" class="secondary" data-action="previous-turn" ${turn === 0 ? "disabled" : ""}>Vorige</button>
        <div class="beats" aria-hidden="true">
          ${dialogue.map((_, index) => `<span class="${index === turn ? "current" : ""}"></span>`).join("")}
          <span class="beat-count">${turn + 1} / ${dialogue.length}</span>
        </div>
        ${turn === dialogue.length - 1 ? start : action("Volgende", "next-turn")}
      </div>
    </div>
    ${fold("Lees het hele gesprek", transcript() + (turn === dialogue.length - 1 ? "" : `<div class="actions">${start}</div>`))}
  </section>`;
}

function read() {
  const start = action("Naar de opdrachten", "next");
  if (concept === "lichtkegel") return lightReading(start);

  const label = concept === "werkbon" ? "Melding · Parkstraat" : "Telefoongesprek";
  const intro = concept === "werkbon" ? "Lees het gesprek. Daarna neem jij de melding over." : "Mila belt haar verhuurder.";
  return `<section class="read-grid">
    <div class="read-intro">
      <span class="eyebrow">${label}</span>
      ${title("Een probleem in huis")}
      <p>${intro}</p>
    </div>
    <div class="source-sheet">${transcript()}</div>
    <div class="actions read-actions">${start}</div>
  </section>`;
}

function optionsMarkup(exercise) {
  if (exercise.evidence || exercise.options) {
    const options = exercise.evidence
      ? dialogue.map(([speaker, line]) => `<span class="speaker">${speaker}</span>${line}`)
      : exercise.options;
    return `<div class="${exercise.evidence ? "evidence-list" : "option-list"}">${options.map((option, index) => `
      <label class="choice">
        <input type="radio" name="answer" value="${index}" required><span>${option}</span>
      </label>`).join("")}</div>`;
  }

  return `<label class="answer-label" for="answer">${exercise.label}</label>
    ${exercise.model
      ? '<textarea id="answer" name="answer" rows="5" spellcheck="false" required></textarea>'
      : '<input type="text" id="answer" name="answer" autocomplete="off" spellcheck="false" required>'}`;
}

function ticket() {
  return `<aside class="ticket" aria-label="Werkbon">
    <span class="eyebrow">Parkstraat</span>
    <h2>Werkbon</h2>
    <dl><dt>Status</dt><dd>${ticketStatus ? "Terugbelactie open" : "Nog in te vullen"}</dd></dl>
  </aside>`;
}

function exercisePage(exercise) {
  const showSource = exercise.phase === "Begrijpen" && !exercise.evidence && !exercise.replay;
  const source = showSource ? fold("Gesprek teruglezen", transcript()) : "";
  const form = `<div class="task">
    <span class="eyebrow">${exercise.phase}</span>
    ${title(exercise.title)}
    ${exercise.prompt ? `<p class="prompt" id="prompt">${exercise.prompt}</p>` : ""}
    <form id="exercise" aria-label="${exercise.title}" ${exercise.prompt ? 'aria-describedby="prompt"' : ""}>
      ${optionsMarkup(exercise)}
      ${exercise.hint ? fold("Hulp in het Engels", `<p lang="en">${exercise.hint}</p>`) : ""}
      <div id="feedback"></div>
      <div class="actions">
        <button type="submit" class="primary" ${response?.done ? "hidden" : ""}>${exercise.model ? "Vergelijk je antwoord" : "Controleer"}</button>
        ${exercise.answers && response && !response.done ? action("Toon voorbeeld", "show-example", "secondary") : ""}
        ${response?.done ? action(step === exercises.length - 1 ? "Les afronden" : "Verder", "next") : ""}
        ${response?.done && exercise.replay ? action("Antwoord aanpassen", "revise", "secondary") : ""}
      </div>
    </form>
    ${source}
  </div>`;
  return concept === "werkbon" && exercise.phase === "Begrijpen"
    ? `<section class="task-grid">${form}${ticket()}</section>`
    : `<section class="task-wrap">${form}</section>`;
}

function modelFeedback(exercise) {
  return `<h2>Voorbeeldantwoord</h2>
    <p class="model-text"></p>
    <h3>Vergelijk met je eigen antwoord</h3>
    <ul>${exercise.rubric.map((item) => `<li>${item}</li>`).join("")}</ul>
    ${exercise.replay ? fold("Lees de twee beurten terug", transcript(exercise.replay)) : ""}`;
}

function render(focus = false) {
  const exercise = exercises[step];
  const phase = step < 0 ? 0 : exercise ? phases.indexOf(exercise.phase) : phases.length;
  progress.innerHTML = phase === phases.length
    ? ""
    : `<span class="progress-label">${phases[phase]}</span><ol class="progress-bar" aria-label="Lesfasen">
        ${phases.map((name, index) => `<li ${index === phase ? 'aria-current="step"' : ""} class="${index <= phase ? "filled" : ""}"><span class="sr-only">${name}</span></li>`).join("")}
      </ol>`;

  if (step < 0) {
    lesson.innerHTML = read();
  } else if (exercise) {
    const hintOpen = lesson.querySelector("form > details")?.open;
    const sourceOpen = lesson.querySelector(".task > details")?.open;
    lesson.innerHTML = exercisePage(exercise);
    if (response) {
      const hint = lesson.querySelector("form > details");
      const source = lesson.querySelector(".task > details");
      if (hint) hint.open = Boolean(hintOpen);
      if (source) source.open = Boolean(sourceOpen);
      restoreResponse(exercise);
    }
  } else {
    lesson.innerHTML = `<section class="task-wrap completed">
      ${title("Les afgerond.")}
      <div class="actions">
        <a class="primary" href="index.html">Bekijk de andere concepten</a>
        ${action("Doe de les opnieuw", "restart", "secondary")}
      </div>
    </section>`;
  }

  if (focus) lesson.querySelector("h1").focus();
}

function restoreResponse(exercise) {
  const form = lesson.querySelector("form");
  const field = form.elements.answer;
  field.value = response.value;
  const feedback = form.querySelector("#feedback");

  if (response.done) {
    if (exercise.options || exercise.evidence) {
      for (const option of field) option.disabled = true;
    } else {
      field.readOnly = true;
    }
  }

  if (response.done && exercise.model) {
    feedback.className = "feedback comparison";
    feedback.innerHTML = modelFeedback(exercise);
    feedback.querySelector(".model-text").textContent = exercise.model;
  } else if (response.example) {
    feedback.className = "feedback";
    feedback.textContent = `${exercise.answers[0]} ${exercise.feedback}`;
  } else if (response.done) {
    feedback.className = "feedback success";
    feedback.textContent = exercise.feedback;
  } else if (response.retry) {
    feedback.className = "feedback retry";
    feedback.textContent = response.retry;
  }

  if (feedback.textContent.trim()) feedback.tabIndex = -1;
  if (!response.done && response.retry) {
    const activeField = exercise.options || exercise.evidence ? field[Number(response.value)] : field;
    activeField.setAttribute("aria-describedby", "feedback");
  }
}

function normalize(value) {
  return value.toLocaleLowerCase("nl").trim().replace(/[.!?]+$/, "").trim().replace(/\s+/g, " ");
}

lesson.addEventListener("submit", (event) => {
  event.preventDefault();
  const field = event.target.elements.answer;
  const value = field.value.trim();
  if (!value) {
    field.setCustomValidity("Schrijf eerst een antwoord.");
    field.reportValidity();
    return;
  }

  const exercise = exercises[step];
  const done = Boolean(exercise.model)
    || (exercise.answers ? exercise.answers.some((answer) => normalize(answer) === normalize(value))
      : Number(value) === exercise.answer);
  const retry = Array.isArray(exercise.retry) ? exercise.retry[Number(value)] : exercise.retry;
  response = { value, done, retry };
  if (exercise === status && done) ticketStatus = true;
  render();
  lesson.querySelector(done ? "#feedback" : '[aria-describedby="feedback"]').focus();
});

lesson.addEventListener("input", (event) => {
  if (event.target.name === "answer" && event.target.type !== "radio") {
    event.target.setCustomValidity("");
  }
});

lesson.addEventListener("click", (event) => {
  const button = event.target.closest("[data-action]");
  if (!button) return;

  switch (button.dataset.action) {
    case "next":
      step++;
      response = undefined;
      render(true);
      break;
    case "next-turn":
    case "previous-turn":
      turn += button.dataset.action === "next-turn" ? 1 : -1;
      render();
      lesson.querySelector(".spotlight").focus();
      break;
    case "show-example":
      response = { value: lesson.querySelector("#answer").value, done: true, example: true };
      render();
      lesson.querySelector("#feedback").focus();
      break;
    case "revise":
      response = { value: response.value };
      render();
      lesson.querySelector("#answer").focus();
      break;
    case "restart":
      step = -1;
      turn = 0;
      ticketStatus = false;
      response = undefined;
      render(true);
      break;
  }
});

render();
