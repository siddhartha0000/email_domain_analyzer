import random
import string

# List of well-known domains
domains = [
    "google.com", "microsoft.com", "amazon.com", "apple.com", "meta.com",
    "netflix.com", "tesla.com", "salesforce.com", "adobe.com", "oracle.com",
    "ibm.com", "intel.com", "cisco.com", "hp.com", "dell.com",
    "twitter.com", "linkedin.com", "snapchat.com", "pinterest.com", "reddit.com", "tiktok.com",
    "mckinsey.com", "bcg.com", "bain.com", "goldmansachs.com", "jpmorgan.com",
    "morganstanley.com", "deloitte.com", "pwc.com", "ey.com", "kpmg.com",
    "uber.com", "airbnb.com", "spotify.com", "shopify.com", "slack.com",
    "zoom.us", "atlassian.com", "stripe.com", "dropbox.com", "nvidia.com",
    "amd.com", "qualcomm.com", "sony.com", "samsung.com", "lg.com",
    "pepsico.com", "cocacola.com", "nike.com", "adidas.com", "mcdonalds.com",
    "starbucks.com", "walmart.com", "target.com", "costco.com", "homedepot.com",
    "disney.com", "warnermedia.com", "nbcuni.com", "fox.com", "viacomcbs.com"
]

# Function to generate a random username
def generate_username():
    length = random.randint(5, 12)
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

# Number of emails to generate
num_emails = 3000

# File path
file_path = "/Users/venkateshpamarthi/Downloads/Internship_assignment/emails.txt"

# Generate and append emails
with open(file_path, "a") as f:
    for _ in range(num_emails):
        username = generate_username()
        domain = random.choice(domains)
        email = f"{username}@{domain}"
        f.write(email + "\n")

print(f"Successfully added {num_emails} emails to {file_path}")