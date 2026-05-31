/**
 * LinkedIn Prospect Capture Bookmarklet
 *
 * Drag this code into your browser bookmarks bar.
 * When viewing a LinkedIn profile, click the bookmarklet to capture
 * the prospect's data and send it to LeadGen.
 *
 * Usage:
 *   1. Create a new bookmark in your browser
 *   2. Set the URL to the minified code below
 *   3. Click it when viewing any LinkedIn profile
 */

(function () {
  const BASE_URL = "http://localhost:5000";
  const CLIENT = localStorage.getItem("leadgen_client") || "";

  function extractProfileData() {
    const url = window.location.href;
    const nameEl = document.querySelector(
      ".text-heading-xlarge, h1, .profile-card-name"
    );
    const headlineEl = document.querySelector(
      ".text-body-medium, .profile-card-headline"
    );
    const companyEl = document.querySelector(
      ".experience-section .profile-section-card .profile-card-subtitle, [class*=experience] [class*=company]"
    );

    let name = nameEl ? nameEl.innerText.trim() : "";
    let headline = headlineEl ? headlineEl.innerText.trim() : "";
    let company = companyEl ? companyEl.innerText.trim() : "";

    const nameParts = name.split(" ");
    const firstName = nameParts[0] || "";
    const lastName = nameParts.slice(1).join(" ") || "";

    return {
      first_name: firstName,
      last_name: lastName,
      title: headline,
      company: company,
      linkedin_url: url,
      source: "bookmarklet",
      captured_at: new Date().toISOString(),
    };
  }

  async function capture() {
    if (!CLIENT) {
      const input = prompt(
        "Enter client name for this prospect:",
        CLIENT
      );
      if (!input) {
        alert("Capture cancelled.");
        return;
      }
      localStorage.setItem("leadgen_client", input);
    }

    const data = extractProfileData();
    const client = localStorage.getItem("leadgen_client");

    if (!data.first_name && !data.linkedin_url) {
      alert(
        "Could not extract profile data. Make sure you're on a LinkedIn profile page."
      );
      return;
    }

    try {
      const resp = await fetch(`${BASE_URL}/campaigns/${encodeURIComponent(client)}/leads`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ leads: [data] }),
      });

      if (resp.ok) {
        const result = await resp.json();
        alert(
          `[v] Prospect captured!\n\nName: ${data.first_name} ${data.last_name}\nCompany: ${data.company}\nClient: ${client}\nLeads added: ${result.added || 1}`
        );
      } else {
        const err = await resp.json();
        alert(`[!] Error: ${err.error || "Unknown"}`);
      }
    } catch (e) {
      alert(`[!] Connection error: ${e.message}\n\nMake sure the API server is running:\npython api/server.py`);
    }
  }

  capture();
})();

/**
 * MINIFIED VERSION (copy this into bookmark URL):
 *
 * javascript:(function(){const BASE_URL="http://localhost:5000";const CLIENT=localStorage.getItem("leadgen_client")||"";function extractProfileData(){const url=window.location.href;const nameEl=document.querySelector(".text-heading-xlarge,h1,.profile-card-name");const headlineEl=document.querySelector(".text-body-medium,.profile-card-headline");const companyEl=document.querySelector(".experience-section .profile-section-card .profile-card-subtitle,[class*=experience] [class*=company]");let name=nameEl?nameEl.innerText.trim():"";let headline=headlineEl?headlineEl.innerText.trim():"";let company=companyEl?companyEl.innerText.trim():"";const nameParts=name.split(" ");const firstName=nameParts[0]||"";const lastName=nameParts.slice(1).join(" ")||"";return{first_name:firstName,last_name:lastName,title:headline,company:company,linkedin_url:url,source:"bookmarklet",captured_at:new Date().toISOString()}}async function capture(){if(!CLIENT){const input=prompt("Enter client name:",CLIENT);if(!input){alert("Cancelled");return}localStorage.setItem("leadgen_client",input)}const data=extractProfileData();const client=localStorage.getItem("leadgen_client");if(!data.first_name&&!data.linkedin_url){alert("Not a LinkedIn profile");return}try{const resp=await fetch(BASE_URL+"/campaigns/"+encodeURIComponent(client)+"/leads",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({leads:[data]})});if(resp.ok){const result=await resp.json();alert("[v] Captured: "+data.first_name+" "+data.last_name+" ("+result.added+" leads)")}else{const err=await resp.json();alert("Error: "+(err.error||"Unknown"))}}catch(e){alert("Connection error: "+e.message+". Start API: python api/server.py")}}capture()})();
 */
