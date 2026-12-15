
# Multi-Tier Social Media Activity and Feed Management System
### A Comparative Study of MySQL and MongoDB

A multi-tier social media application built using **Streamlit, FastAPI, Python, MySQL, and MongoDB**. This project compares relational and document-oriented databases using common social media workloads.

## Project Overview

Social media applications generate different types of connected data, including users, posts, likes, comments, replies, shares, views, follows, and messages.

This project implements the same logical social media entities using MySQL and MongoDB to study their differences in data modeling, flexibility, and query execution performance.

MySQL serves as the main application database, while MongoDB is implemented as a parallel database for controlled comparison.

## Objectives

- Develop a multi-tier social media application.
- Implement relational and document-based database models.
- Compare MySQL and MongoDB across five workloads.
- Measure database execution times.
- Visualize benchmark results using Streamlit.

## System Architecture

```text
User
  |
  v
Streamlit Frontend
  |
  v
FastAPI Backend
  |
  v
MySQL Database

MongoDB Parallel Implementation
  |
  v
Benchmark Scripts
  |
  v
CSV Results
  |
  v
Streamlit Comparison Dashboard
```

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Frontend | Streamlit |
| Backend | FastAPI |
| Main Database | MySQL |
| Experimental Database | MongoDB |
| Results Storage | CSV |
| Visualization | Streamlit |

## Application Features

- User registration and login
- User profile management
- Text, image, video, and poll posts
- Likes and comments
- Replies to comments
- Shares and views
- Follow relationships
- Feed operations
- Messages and notifications

## Database Design

### MySQL

Uses relational tables with primary keys, foreign keys, and relationships.

Tables include:

`users`, `posts`, `follows`, `likes`, `comments`, `comment_replies`, `shares`, `views`, `messages`, and `notifications`.

### MongoDB

Uses collections and BSON documents to represent the same logical entities with flexible document structures.

## Benchmark Methodology

Five workloads were implemented for comparison:

1. **Insert:** Adding records.
2. **Read:** Retrieving stored post data.
3. **Feed:** Retrieving follower-based feeds.
4. **Activity Aggregation:** Retrieving likes, comments, shares, and views.
5. **Nested Comments:** Retrieving comments and their replies.

### Controlled Dataset

The experiment used the following dataset and was repeated 10 times.

| Entity | Count |
|---|---:|
| Users | 20 |
| Posts | 50 |
| Follows | 60 |
| Likes | 200 |
| Comments | 100 |
| Replies | 150 |
| Shares | 100 |
| Views | 300 |

## Experimental Results

Lower execution time indicates faster execution in the tested environment.

| Workload | MySQL (s) | MongoDB (s) | Faster |
|---|---:|---:|---|
| Insert | 0.070755 | 0.015735 | MongoDB |
| Read | 0.068313 | 0.057794 | MongoDB |
| Feed | 0.065371 | 0.066304 | MySQL |
| Activity Aggregation | 0.314160 | 2.299684 | MySQL |
| Nested Comments | 0.053459 | 0.984530 | MySQL |

## Key Findings

- MongoDB recorded lower execution times for Insert and Read.
- MySQL performed slightly better for Feed.
- MySQL recorded lower execution times for Activity Aggregation and Nested Comments.
- Database performance depends on workload characteristics, data relationships, and query patterns.

**Note:** These results are specific to the project's local experimental setup and should not be considered universal database performance rankings.

## Limitations

- Limited dataset size.
- Single local deployment.
- Full end-to-end user-perceived latency was not measured.
- Distributed deployments and production-scale traffic were not evaluated.

## Future Work

- Test larger datasets.
- Compare additional indexing strategies.
- Evaluate concurrent users.
- Test distributed deployments.
- Measure end-to-end response time.
- Explore more complex feed workloads.

## Authors

- B. Sripraharsha Reddy

Department of Computer Science and Engineering  
Amrita Vishwa Vidyapeetham, Amaravati Campus
