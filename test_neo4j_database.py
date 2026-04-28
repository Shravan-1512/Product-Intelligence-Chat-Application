"""
Test Neo4j connection with database name.
"""

from neo4j import GraphDatabase
import os
from dotenv import load_dotenv

load_dotenv()

neo4j_uri = os.getenv("NEO4J_URI")
neo4j_user = os.getenv("NEO4J_USERNAME")
neo4j_pass = os.getenv("NEO4J_PASSWORD")

# IMPORTANT: Specify your database name here
database_name = "pumaproducts"  # CHANGE THIS

driver = GraphDatabase.driver(neo4j_uri, auth=(neo4j_user, neo4j_pass))

print(f"🔍 Testing connection to database: {database_name}\n")

try:
    # Connect to specific database
    with driver.session(database=database_name) as session:
        # Check nodes
        result = session.run("MATCH (n) RETURN count(n) as count")
        count = result.single()["count"]
        print(f"✅ Connected! Total nodes: {count}")
        
        # Check brands
        brands = session.run("MATCH (b:brand) RETURN b.name as name LIMIT 5").data()
        print(f"📦 Brands: {[b['name'] for b in brands]}")
        
        # Check products
        products = session.run("MATCH (p:product) RETURN count(p) as count").single()
        print(f"🛍️  Products: {products['count']}")
        
except Exception as e:
    print(f"❌ Error: {e}")
    print("\n💡 Available databases:")
    with driver.session() as session:
        dbs = session.run("SHOW DATABASES").data()
        for db in dbs:
            print(f"   • {db['name']}")

driver.close()