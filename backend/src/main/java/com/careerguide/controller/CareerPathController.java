package com.careerguide.controller;

import com.careerguide.entity.CareerPath;
import com.careerguide.service.CareerPathService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequestMapping("/api/career-paths")
@RequiredArgsConstructor
public class CareerPathController {

    private final CareerPathService careerPathService;

    @GetMapping
    public ResponseEntity<List<CareerPath>> getCareerPaths() {
        return ResponseEntity.ok(careerPathService.getCareerPaths());
    }

    @GetMapping("/{id}")
    public ResponseEntity<CareerPath> getCareerPath(@PathVariable Long id) {
        return ResponseEntity.ok(careerPathService.getCareerPathById(id));
    }
}
