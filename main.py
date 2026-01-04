import requests
import re
import json
from groq import Groq

# =============================
# CONFIGURATION
# =============================
APIFY_TOKEN = ""  # <-- replace with your Apify token
ACTOR_ID = ""
GROQ_API_KEY = ""  # Groq API key

def analyze_comment_toxicity(comment_text):
    """Analyze comment for toxicity, threats, and harassment using Groq API."""
    try:
        client = Groq(api_key=GROQ_API_KEY)
        
        prompt = f"""
        Analyze the following social media comment for toxicity, threats, and harassment. 
        Provide a JSON response with the following structure:
        {{
            "toxicity_level": "low/medium/high",
            "threat_level": "none/low/medium/high", 
            "harassment_level": "none/low/medium/high",
            "overall_safety": "safe/concerning/dangerous",
            "explanation": "brief explanation of the analysis"
        }}
        
        Comment to analyze: "{comment_text}"
        
        Consider:
        - Toxicity: offensive, rude, disrespectful language
        - Threats: direct or implied threats of violence or harm
        - Harassment: targeted abuse, bullying, or intimidation
        
        Respond only with valid JSON.
        """
        
        response = client.chat.completions.create(
            messages=[
                {
                    "role": "user", 
                    "content": prompt
                }
            ],
            model="llama-3.1-8b-instant",
            temperature=0.1,
            max_tokens=200
        )
        
        result = json.loads(response.choices[0].message.content)
        return result
        
    except Exception as e:
        print(f"Error analyzing comment: {e}")
        return {
            "toxicity_level": "unknown",
            "threat_level": "unknown", 
            "harassment_level": "unknown",
            "overall_safety": "unknown",
            "explanation": "Analysis failed"
        }

def extract_shortcode(post_url):
    """Extract Instagram post shortcode from the URL."""
    match = re.search(r"/p/([A-Za-z0-9_-]+)/", post_url)
    return match.group(1) if match else None


def get_comments_from_post(post_url):
    """Scrape comments from a specific Instagram post."""
    shortcode = extract_shortcode(post_url)
    if not shortcode:
        print("Invalid Instagram post URL.")
        return []

    input_data = {
        "directUrls": [post_url],
        "resultsType": "posts",
        "resultsLimit": 1,
        "comments": True,
        "includeCommentReplies": True,
        "commentsLimit": 30  # Get up to 30 comments
    }

    print("Scraping comments from post...")
    response = requests.post(
        f"https://api.apify.com/v2/acts/{ACTOR_ID}/run-sync-get-dataset-items?token={APIFY_TOKEN}",
        json=input_data
    )

    if response.status_code != 200 and response.status_code != 201:
        print("Failed to fetch data - HTTP error")
        return []

    data = response.json()
    comments = []
    for item in data:
        if "latestComments" in item:
            for comment in item["latestComments"]:
                comment_username = comment.get("ownerUsername", "Unknown")
                comment_text = comment.get("text", "")
                
                # Analyze toxicity if comment has text
                if comment_text.strip():
                    print(f"Analyzing comment from @{comment_username}...")
                    toxicity_analysis = analyze_comment_toxicity(comment_text)
                else:
                    toxicity_analysis = {
                        "toxicity_level": "none",
                        "threat_level": "none", 
                        "harassment_level": "none",
                        "overall_safety": "safe",
                        "explanation": "Empty comment"
                    }
                
                comments.append({
                    "username": comment_username, 
                    "text": comment_text,
                    "toxicity_analysis": toxicity_analysis
                })

    print(f"Found {len(comments)} comments.")
    return comments


def get_latest_post_comments(username):
    """Scrape comments from the latest post of a given username."""
    input_data = {
        "directUrls": [f"https://www.instagram.com/{username}/"],
        "resultsType": "posts",
        "resultsLimit": 5,  # Get more posts to have more comments
        "comments": True,
        "includeCommentReplies": True,
        "commentsLimit": 30  # Limit comments per post
    }

    print(f"Scraping latest post comments for @{username}...")
    response = requests.post(
        f"https://api.apify.com/v2/acts/{ACTOR_ID}/run-sync-get-dataset-items?token={APIFY_TOKEN}",
        json=input_data
    )

    if response.status_code != 200 and response.status_code != 201:
        print("Failed to fetch data - HTTP error")
        return []

    data = response.json()
    comments = []
    comment_count = 0
    max_comments = 30
    
    for item in data:
        if comment_count >= max_comments:
            break
            
        if "latestComments" in item:
            for comment in item["latestComments"]:
                if comment_count >= max_comments:
                    break
                    
                comment_username = comment.get("ownerUsername", "Unknown")
                comment_text = comment.get("text", "")
                
                # Analyze toxicity if comment has text
                if comment_text.strip():
                    print(f"Analyzing comment {comment_count + 1}/{max_comments} from @{comment_username}...")
                    toxicity_analysis = analyze_comment_toxicity(comment_text)
                else:
                    toxicity_analysis = {
                        "toxicity_level": "none",
                        "threat_level": "none", 
                        "harassment_level": "none",
                        "overall_safety": "safe",
                        "explanation": "Empty comment"
                    }
                
                comments.append({
                    "username": comment_username, 
                    "text": comment_text,
                    "toxicity_analysis": toxicity_analysis
                })
                comment_count += 1

    print(f"Found {len(comments)} comments from @{username}'s latest post.")
    return comments


# =============================
# MAIN EXECUTION
# =============================
if __name__ == "__main__":
    choice = input("Enter '1' for username or '2' for post URL: ").strip()

    if choice == "1":
        username = input("Enter Instagram username: ").strip().replace("@", "")
        comments = get_latest_post_comments(username)
    elif choice == "2":
        post_url = input("Enter Instagram post URL: ").strip()
        comments = get_comments_from_post(post_url)
    else:
        print("Invalid choice.")
        comments = []

    if comments:
        print("\nExtracted Comments with Toxicity Analysis:")
        print("=" * 80)
        for i, comment in enumerate(comments, 1):
            analysis = comment['toxicity_analysis']
            
            # Create safety indicator
            safety_indicator = {
                "safe": "✅ SAFE",
                "concerning": "⚠️ CONCERNING", 
                "dangerous": "🚨 DANGEROUS",
                "unknown": "❓ UNKNOWN"
            }.get(analysis['overall_safety'], "❓ UNKNOWN")
            
            try:
                print(f"\n{i}. @{comment['username']}: {comment['text']}")
                print(f"   {safety_indicator}")
                print(f"   Toxicity: {analysis['toxicity_level'].upper()} | Threats: {analysis['threat_level'].upper()} | Harassment: {analysis['harassment_level'].upper()}")
                if analysis['explanation']:
                    print(f"   Analysis: {analysis['explanation']}")
            except UnicodeEncodeError:
                # Handle emojis and special characters
                safe_comment = comment['text'].encode('ascii', 'ignore').decode('ascii')
                print(f"\n{i}. @{comment['username']}: {safe_comment} [emojis removed]")
                print(f"   {safety_indicator}")
                print(f"   Toxicity: {analysis['toxicity_level'].upper()} | Threats: {analysis['threat_level'].upper()} | Harassment: {analysis['harassment_level'].upper()}")
                if analysis['explanation']:
                    print(f"   Analysis: {analysis['explanation']}")
        print("=" * 80)
    else:
        print("No comments found.")
