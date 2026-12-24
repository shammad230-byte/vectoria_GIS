# -*- coding: utf-8 -*-
import os
import arcpy


class Toolbox(object):
    def __init__(self):
        self.label = "Vectoria Tools"
        self.alias = "vectoria"
        self.tools = [CreateSurveyGDB, CheckPoints]


def param(label, name, datatype, **kwargs):
    options = {"parameterType": "Required", "direction": "Input"}
    options.update(kwargs)
    return arcpy.Parameter(displayName=label, name=name, datatype=datatype, **options)


class CreateSurveyGDB(object):
    def __init__(self):
        self.label = "Create Survey Geodatabase"
        self.description = "Creates a file geodatabase with a point feature class and a domain."

    def getParameterInfo(self):
        folder = param("Output folder", "folder", "DEFolder")
        name = param("Geodatabase name", "name", "GPString")
        name.value = "Survey"
        sr = param("Coordinate system", "sr", "GPSpatialReference")
        sr.value = arcpy.SpatialReference(4326)
        out = param("Output points", "out", "DEFeatureClass",
                    parameterType="Derived", direction="Output")
        return [folder, name, sr, out]

    def execute(self, parameters, messages):
        folder = parameters[0].valueAsText
        name = parameters[1].valueAsText
        gdb = os.path.join(folder, name + ".gdb")
        if arcpy.Exists(gdb):
            messages.addErrorMessage("Geodatabase already exists. Choose another name.")
            raise arcpy.ExecuteError

        arcpy.management.CreateFileGDB(folder, name)
        arcpy.management.CreateDomain(gdb, "PointType", "Survey point type", "TEXT", "CODED")
        for code, text in [("CTRL", "Control point"), ("TOPO", "Topographic point"),
                           ("BM", "Benchmark")]:
            arcpy.management.AddCodedValueToDomain(gdb, "PointType", code, text)

        fc = arcpy.management.CreateFeatureclass(
            gdb, "Survey_Points", "POINT", spatial_reference=parameters[2].value)[0]
        arcpy.management.AddField(fc, "PointName", "TEXT", field_length=50)
        arcpy.management.AddField(fc, "PointType", "TEXT", field_length=10,
                                  field_domain="PointType")
        arcpy.management.AddField(fc, "Elevation", "DOUBLE")
        parameters[3].value = fc
        messages.addMessage("Created: " + fc)


class CheckPoints(object):
    def __init__(self):
        self.label = "Check Point Data Quality"
        self.description = "Reports empty geometry, empty values and duplicate locations."

    def getParameterInfo(self):
        layer = param("Point layer", "layer", "GPFeatureLayer")
        layer.filter.list = ["Point"]
        fields = param("Required fields", "fields", "Field", multiValue=True)
        fields.parameterDependencies = [layer.name]
        return [layer, fields]

    def execute(self, parameters, messages):
        layer = parameters[0].valueAsText
        fields = [f.strip("'") for f in parameters[1].valueAsText.split(";")]
        no_shape, empty, duplicates = [], [], []
        seen = set()

        with arcpy.da.SearchCursor(layer, ["OID@", "SHAPE@XY"] + fields) as cursor:
            for row in cursor:
                oid, xy, values = row[0], row[1], row[2:]
                if xy is None or xy[0] is None:
                    no_shape.append(oid)
                else:
                    key = (round(xy[0], 7), round(xy[1], 7))
                    if key in seen:
                        duplicates.append(oid)
                    seen.add(key)
                if any(v is None or str(v).strip() == "" for v in values):
                    empty.append(oid)

        for title, ids in [("Empty geometry", no_shape), ("Empty values", empty),
                           ("Duplicate locations", duplicates)]:
            text = "{}: {}".format(title, len(ids))
            if ids:
                messages.addWarningMessage(text + " (first IDs: {})".format(ids[:20]))
            else:
                messages.addMessage(text)
