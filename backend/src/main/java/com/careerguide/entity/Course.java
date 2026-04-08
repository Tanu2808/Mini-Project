package com.careerguide.entity;

import io.hypersistence.utils.hibernate.type.json.JsonType;
import jakarta.persistence.*;
import lombok.*;
import org.hibernate.annotations.Type;

import java.util.List;
import java.util.UUID;

@Entity
@Table(name = "courses")
@Data
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class Course {

    @Id
    @Column(columnDefinition = "VARCHAR(36)")
    private String id;

    @Column(nullable = false)
    private String title;

    @Column(nullable = false)
    private String provider;

    @Column
    private String domain;

    @Column(columnDefinition = "TEXT")
    private String description;

    @Column
    private String url;

    @Column
    private String level; // Beginner, Intermediate, Advanced

    @Type(JsonType.class)
    @Column(name = "skills_covered", columnDefinition = "json")
    private List<String> skillsCovered;

    @PrePersist
    public void generateId() {
        if (id == null) {
            id = UUID.randomUUID().toString();
        }
    }
}
